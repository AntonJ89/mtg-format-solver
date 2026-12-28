package mtgsim;

import java.io.*;
import java.nio.file.Files;
import java.util.*;
import java.util.concurrent.ConcurrentLinkedQueue;

import com.google.common.eventbus.Subscribe;

import forge.deck.Deck;
import forge.game.*;
import forge.game.card.Card;
import forge.game.event.GameEventTurnPhase;
import forge.game.phase.PhaseType;
import forge.game.player.*;
import forge.game.zone.ZoneType;
import forge.player.GamePlayerUtil;
import forge.util.GameScope;
import forge.util.MyRandom;

/**
 * Loads a position from a real game and lets the AI play it to the end of that turn, several times with the library
 * shuffled again. Writes the log of each try, then both boards as the turn ended.
 *
 * Args: positions.txt samples out.txt [ai]   (ai: see {@link PlayerSpec}; leave it out for Forge's default)
 * positions.txt: "=== id" and then the lines of a Forge {@link GameState}, for every position. p0 is the player we follow.
 */
public class TurnRunner {
    public static void main(String[] a) throws Exception {
        MatchupRunner.init();
        String ai = a.length > 3 ? a[3] : null;
        int samples = Integer.parseInt(a[1]);
        List<StringWriter> results = new ArrayList<>();
        ConcurrentLinkedQueue<Runnable> jobs = new ConcurrentLinkedQueue<>();
        for (String block : Files.readString(new File(a[0]).toPath()).split("(?m)^=== ")) {
            if (block.isBlank()) continue;
            List<String> lines = new ArrayList<>(block.lines().toList());
            String id = lines.remove(0).trim();
            for (int s = 0; s < samples; s++) {
                StringWriter w = new StringWriter();
                int sample = s;
                results.add(w);
                jobs.add(() -> play(id, lines, sample, ai, new PrintWriter(w, true)));
            }
        }
        List<Thread> threads = new ArrayList<>();
        for (int t = 0; t < Integer.getInteger("threads", Math.max(1, Runtime.getRuntime().availableProcessors() - 1)); t++) {
            // the name matters: on any other thread Forge applies the state later, while the game already runs
            Thread th = new Thread(null, () -> {
                for (Runnable r; (r = jobs.poll()) != null; ) r.run();
            }, "Game-w" + t, 512L << 20);
            th.start();
            threads.add(th);
        }
        for (Thread th : threads) th.join();
        try (PrintWriter out = new PrintWriter(new FileWriter(a[2]))) {
            for (StringWriter w : results) out.print(w);
        }
        System.exit(0);
    }

    static void play(String id, List<String> lines, int sample, String ai, PrintWriter out) {
        GameScope.isolate();
        MyRandom.setRandom(new Random(id.hashCode() * 7919L + sample));
        GameRules rules = new GameRules(GameType.Constructed);
        rules.setAppliedVariants(EnumSet.of(GameType.Constructed));
        rules.setGamesPerMatch(1);
        rules.setSimTimeout(120);
        Deck filler = new Deck(); // only so the game can start: the position replaces every zone
        filler.getMain().add("Mountain", 60);
        RegisteredPlayer me = new RegisteredPlayer(filler), opp = new RegisteredPlayer(filler);
        me.setPlayer(GamePlayerUtil.createAiPlayer("ME", 0));
        opp.setPlayer(GamePlayerUtil.createAiPlayer("OPP", 1));
        Match match = new Match(rules, List.of(me, opp), "turn");
        Game g = match.createGame();
        g.setNoGUIUser();
        if (ai != null) for (Player p : g.getRegisteredPlayers()) PlayerSpec.apply(p, ai);
        int[] start = {0};
        g.subscribeToEvents(new Object() {
            @Subscribe
            public void onPhase(GameEventTurnPhase e) {
                if (e.phase() == PhaseType.CLEANUP && start[0] > 0) stop(g);
            }
        });
        out.println("=== " + id + " try " + sample);
        try {
            match.startGame(g, () -> {
                GameState state = new GameState();
                state.parse(lines);
                state.applyToGame(g);
                for (Player p : g.getRegisteredPlayers()) {
                    p.shuffle(null);
                    // lands such as Sacred Foundry charged their owner 2 life while the board was set up
                    p.setLife(life(lines, p == g.getRegisteredPlayers().get(0) ? "p0life=" : "p1life="), null);
                }
                start[0] = g.getGameLog().getLogEntries(null).size();
            });
        } catch (Throwable t) {
            out.println("ERROR " + t);
        }
        List<GameLogEntry> log = g.getGameLog().getLogEntries(null); // newest first
        for (int k = log.size() - 1 - start[0]; k >= 0; k--) {
            if (log.get(k).type() != GameLogEntryType.PHASE) out.println(log.get(k).type() + "\t" + log.get(k).message().replace("\n", " "));
        }
        for (Player p : g.getRegisteredPlayers()) {
            StringBuilder sb = new StringBuilder("END " + p.getName() + " life " + p.getLife() + " |");
            for (Card c : p.getCardsIn(ZoneType.Battlefield)) {
                sb.append(' ').append(c.getName());
                if (c.isCreature()) sb.append(' ').append(c.getNetPower()).append('/').append(c.getNetToughness());
                if (c.isTapped()) sb.append(" T");
                if (c.getAttachedTo() != null) sb.append(" on ").append(c.getAttachedTo().getName());
                sb.append(';');
            }
            out.println(sb);
        }
    }

    private static int life(List<String> lines, String key) {
        for (String l : lines) if (l.startsWith(key)) return Integer.parseInt(l.substring(key.length()));
        throw new IllegalArgumentException("no " + key);
    }

    private static void stop(Game g) {
        if (!g.isGameOver()) g.setGameOver(GameEndReason.Draw);
    }
}
