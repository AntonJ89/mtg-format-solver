package mtgsim;

import java.io.File;
import java.io.FileWriter;
import java.io.PrintWriter;
import java.util.*;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;

import forge.GuiDesktop;
import forge.deck.Deck;
import forge.deck.io.DeckSerializer;
import forge.game.*;
import forge.game.player.Player;
import forge.game.player.RegisteredPlayer;
import forge.gui.GuiBase;
import forge.model.FModel;
import forge.player.GamePlayerUtil;
import forge.util.GameScope;
import forge.util.MyRandom;
import forge.view.TimeLimitedCodeBlock;

/**
 * Plays N independent Bo1 games of deck A vs deck B with Forge's AI on both sides and writes one
 * JSON line per game. Play/draw alternates by global game index: even index = A on the play.
 *
 * Args: deckA.dck deckB.dck games firstIndex seed timeoutSec out.jsonl [mc:on|off]
 */
public class MatchupRunner {
    /** Where this thread's games write their full logs; null or empty = nowhere. */
    static final ThreadLocal<String> TRACE_DIR = ThreadLocal.withInitial(() -> System.getenv("MTGSIM_TRACE"));

    public static void main(String[] args) throws Exception {
        if (args.length < 7) {
            System.err.println("usage: deckA deckB games firstIndex seed timeoutSec out.jsonl [on|off]");
            System.exit(2);
        }
        init();
        run(args);
        System.exit(0);
    }

    /** Loads Forge; once per process, before any run. */
    static void init() {
        GuiBase.setInterface(new GuiDesktop());
        FModel.initialize(null, null);
    }

    /** One worker's games. Forge must be initialized; several runs may go on in different threads (see SimServer). */
    static void run(String[] args) throws Exception {
        File fa = new File(args[0]), fb = new File(args[1]);
        int games = Integer.parseInt(args[2]);
        int firstIndex = Integer.parseInt(args[3]);
        long seed = Long.parseLong(args[4]);
        int timeout = Integer.parseInt(args[5]);
        String out = args[6];
        Boolean mc = args.length > 7 ? "on".equals(args[7]) : null;

        MyRandom.setRandom(new Random(seed));

        Deck da = DeckSerializer.fromFile(fa), db = DeckSerializer.fromFile(fb);
        if (da == null || db == null) throw new IllegalStateException("could not load decks");

        try (PrintWriter pw = new PrintWriter(new FileWriter(out, true))) {
            for (int i = 0; i < games; i++) {
                int gi = firstIndex + i;
                boolean aOnPlay = gi % 2 == 0;
                pw.println(playOne(da, db, aOnPlay, timeout, mc, gi));
                pw.flush();
            }
        }
    }

    static String playOne(Deck da, Deck db, boolean aOnPlay, int timeout, Boolean mc, int gi) {
        return playOne(da, db, aOnPlay, timeout, mc, gi, null);
    }

    /** As above; {@code players} (null, or a {@link PlayerSpec} for A and one for B) gives each side its own strength. */
    static String playOne(Deck da, Deck db, boolean aOnPlay, int timeout, Boolean mc, int gi, String[] players) {
        GameScope.isolate(); // the game must not depend on games before it or next to it
        GameRules rules = new GameRules(GameType.Constructed);
        rules.setAppliedVariants(EnumSet.of(GameType.Constructed));
        rules.setGamesPerMatch(1);
        rules.setSimTimeout(timeout);
        rules.setForcedStartingPlayer(aOnPlay ? 0 : 1);

        RegisteredPlayer ra = new RegisteredPlayer(da);
        ra.setPlayer(GamePlayerUtil.createAiPlayer("A", 0));
        RegisteredPlayer rb = new RegisteredPlayer(db);
        rb.setPlayer(GamePlayerUtil.createAiPlayer("B", 1));
        Match match = new Match(rules, List.of(ra, rb), "sim");
        final Game g = match.createGame();
        g.setNoGUIUser();
        if (mc != null) g.AI_FLAT_MONTE_CARLO = mc;
        // Each side's strength (see PlayerSpec) comes from the caller, or from MTGSIM_AI_A and MTGSIM_AI_B
        for (Player p : g.getRegisteredPlayers()) {
            boolean isA = p.getRegisteredPlayer() == ra;
            String spec = players != null ? players[isA ? 0 : 1] : System.getenv(isA ? "MTGSIM_AI_A" : "MTGSIM_AI_B");
            if (spec == null || spec.isEmpty()) continue;
            PlayerSpec.apply(p, spec);
            // a search may use half of what is left of this: its own time limit should decide
            if (spec.startsWith("deep")) g.AI_TIMEOUT = 60;
        }

        // MTGSIM_STATE=1 adds a STATE line per player (life, hand, board, open mana) to the traced log
        if (System.getenv("MTGSIM_STATE") != null) g.subscribeToEvents(new StateTracer(g));

        long t0 = System.nanoTime();
        String status = "ok";
        String err = "";
        try {
            TimeLimitedCodeBlock.runWithTimeout(() -> match.startGame(g), timeout, TimeUnit.SECONDS);
        } catch (TimeoutException e) {
            status = "timeout";
        } catch (Throwable e) {
            status = "error";
            err = String.valueOf(e).replace("\\", "/").replace("\"", "'");
        } finally {
            if (!g.isGameOver()) g.setGameOver(GameEndReason.Draw);
        }
        long ms = (System.nanoTime() - t0) / 1_000_000;

        // Optional trace: MTGSIM_TRACE=<dir> writes each game's full log (oldest first) to <dir>/game_<i>.log
        String traceDir = TRACE_DIR.get();
        if (traceDir != null && !traceDir.isEmpty()) {
            try (PrintWriter tw = new PrintWriter(new FileWriter(new File(traceDir, "game_" + gi + ".log")))) {
                List<GameLogEntry> entries = g.getGameLog().getLogEntries(null);
                for (int k = entries.size() - 1; k >= 0; k--) {
                    GameLogEntry e = entries.get(k);
                    tw.println(e.type().name() + "\t" + e.message().replace("\n", " "));
                }
                // SEEN lines: main-deck cards that left the library during the game (drawn, milled, tutored...),
                // so per-card audits can divide casts by copies actually seen rather than copies in the deck.
                for (Player p : g.getRegisteredPlayers()) {
                    boolean isA = p.getRegisteredPlayer() == ra;
                    Map<String, Integer> left = new TreeMap<>();
                    for (Map.Entry<forge.item.PaperCard, Integer> e : (isA ? da : db).getMain()) {
                        left.merge(e.getKey().getName(), e.getValue(), Integer::sum);
                    }
                    for (forge.game.card.Card c : p.getCardsIn(forge.game.zone.ZoneType.Library)) {
                        left.computeIfPresent(c.getName(), (k, v) -> v - 1);
                    }
                    for (Map.Entry<String, Integer> e : left.entrySet()) {
                        if (e.getValue() > 0) tw.println("SEEN\t" + (isA ? "A" : "B") + "\t" + e.getKey() + "\t" + e.getValue());
                    }
                }
            } catch (Exception ignored) {
            }
        }

        GameOutcome o = g.getOutcome();
        String winner = "draw";
        // A game stopped by the time limit has no winner, though Forge's outcome can still name one.
        if (status.equals("ok") && o != null && !o.isDraw()) winner = o.isWinner(ra) ? "A" : "B";
        int turns = o != null ? o.getLastTurnNumber() : -1;
        String reason = o != null && o.getWinCondition() != null ? o.getWinCondition().name() : "";
        int lifeA = -1, lifeB = -1;
        for (Player p : g.getRegisteredPlayers()) {
            if (p.getRegisteredPlayer() == ra) lifeA = p.getLife(); else lifeB = p.getLife();
        }
        String started = g.getStartingPlayer() == null ? "?" : (g.getStartingPlayer().getRegisteredPlayer() == ra ? "A" : "B");
        return String.format(Locale.ROOT,
                "{\"game\":%d,\"a_on_play\":%b,\"started\":\"%s\",\"winner\":\"%s\",\"turns\":%d,\"ms\":%d,\"status\":\"%s\",\"reason\":\"%s\",\"life_a\":%d,\"life_b\":%d,\"error\":\"%s\"}",
                gi, aOnPlay, started, winner, turns, ms, status, reason, lifeA, lifeB, err);
    }
}
