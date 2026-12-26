package mtgsim;

import java.io.File;
import java.io.FileWriter;
import java.io.PrintWriter;
import java.util.*;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import forge.ai.SideboardAdvisor;
import forge.deck.CardPool;
import forge.deck.Deck;
import forge.deck.DeckSection;
import forge.deck.io.DeckSerializer;
import forge.game.*;
import forge.game.player.Player;
import forge.game.player.RegisteredPlayer;
import forge.item.PaperCard;
import forge.player.GamePlayerUtil;
import forge.util.MyRandom;

/**
 * Plays N independent best-of-3 matches of deck A vs deck B with Forge's AI on both sides and writes one JSON line
 * per match, with its games nested. Each game is a {@link MatchupRunner#playOne} game.
 *
 * Game 1 uses the registered main decks; the die roll alternates by match index (even = A wins it). From game 2 on
 * both decks are in their sideboarded configuration and the loser of the previous game makes the play/draw choice.
 * After a drawn (or timed-out) game the same player chooses again, and the game does not count towards the two wins.
 *
 * The sideboarded configurations are deck files, prepared by simulate_bo3.py from the sideboard plans. In their place:
 *   "-"     keep the game 1 deck
 *   "auto"  let Forge's own SideboardAdvisor choose the swaps (for matchups that have no plan)
 */
public class MatchRunner {
    /** Draws and timeouts are replayed, up to this many games in total. */
    static final int MAX_GAMES = 5;
    private static final Pattern WINNER = Pattern.compile("\"winner\":\"(\\w+)\"");
    private static final Pattern STATUS = Pattern.compile("\"status\":\"(\\w+)\"");
    private static final Pattern TURNS = Pattern.compile("\"turns\":(-?\\d+)");
    private static final Pattern MS = Pattern.compile("\"ms\":(\\d+)");

    /** One player's decks and play/draw preference. */
    static final class Side {
        final Deck game1, onPlay, onDraw;
        final boolean choosesPlay;

        Side(Deck game1, Deck onPlay, Deck onDraw, boolean choosesPlay) {
            this.game1 = game1;
            this.onPlay = onPlay;
            this.onDraw = onDraw;
            this.choosesPlay = choosesPlay;
        }
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 14) {
            System.err.println("usage: deckA deckB matches firstIndex seed timeoutSec out.jsonl on|off|default"
                    + " postA_play postA_draw postB_play postB_draw choiceA choiceB   (post: file.dck, - or auto; choice: play|draw)");
            System.exit(2);
        }
        MatchupRunner.init();
        run(args);
        System.exit(0);
    }

    /** One worker's matches. Forge must be initialized; several runs may go on in different threads (see SimServer). */
    static void run(String[] args) throws Exception {
        int matches = Integer.parseInt(args[2]);
        int firstIndex = Integer.parseInt(args[3]);
        long seed = Long.parseLong(args[4]);
        int timeout = Integer.parseInt(args[5]);
        Boolean mc = "default".equals(args[7]) ? null : (Boolean) "on".equals(args[7]);

        Deck da = load(args[0]), db = load(args[1]);
        Side a = new Side(da, post(args[8], da, db, "A"), post(args[9], da, db, "A"), "play".equals(args[12]));
        Side b = new Side(db, post(args[10], db, da, "B"), post(args[11], db, da, "B"), "play".equals(args[13]));

        try (PrintWriter pw = new PrintWriter(new FileWriter(args[6], true))) {
            for (int i = 0; i < matches; i++) {
                int mi = firstIndex + i;
                // seeded per match, so a match does not depend on how the run was split over workers
                MyRandom.setRandom(new Random(seed * 1_000_003L + mi));
                pw.println(playMatch(a, b, mi, timeout, mc));
                pw.flush();
            }
        }
    }

    static Deck load(String path) {
        Deck d = DeckSerializer.fromFile(new File(path));
        if (d == null) throw new IllegalStateException("could not load deck " + path);
        return d;
    }

    static Deck post(String spec, Deck own, Deck opponent, String who) {
        if ("-".equals(spec)) return own;
        return "auto".equals(spec) ? advised(own, opponent, who) : load(spec);
    }

    /** The deck after the swaps Forge's SideboardAdvisor makes against this opponent. */
    static Deck advised(Deck own, Deck opponent, String who) {
        RegisteredPlayer ro = new RegisteredPlayer(own), rp = new RegisteredPlayer(opponent);
        ro.setPlayer(GamePlayerUtil.createAiPlayer("A", 0));
        rp.setPlayer(GamePlayerUtil.createAiPlayer("B", 1));
        GameRules rules = new GameRules(GameType.Constructed);
        // the advisor only needs a player whose game can build card objects; this game is never started
        Player owner = new Match(rules, List.of(ro, rp), "advice").createGame().getPlayers().get(0);
        List<PaperCard> main = own.getMain().toFlatList();
        List<PaperCard> side = own.getOrCreate(DeckSection.Sideboard).toFlatList();
        SideboardAdvisor.Result r = SideboardAdvisor.advise(owner, main, side, List.of(opponent.getMain().toFlatList()),
                List.of(opponent.getName()), SideboardAdvisor.maxSwapsFor(main.size()));
        Deck boarded = new Deck(own, own.getName());
        CardPool newMain = boarded.getMain(), newSide = boarded.getOrCreate(DeckSection.Sideboard);
        for (SideboardAdvisor.Swap s : r.swaps) {
            newMain.remove(s.out, 1);
            newSide.add(s.out, 1);
            newSide.remove(s.in, 1);
            newMain.add(s.in, 1);
        }
        System.out.println("AUTO_SIDEBOARD\t" + who + "\t" + r.swaps);
        return boarded;
    }

    static String playMatch(Side a, Side b, int mi, int timeout, Boolean mc) {
        int winsA = 0, winsB = 0, turns = 0;
        long ms = 0;
        String status = "ok";
        boolean aChooses = mi % 2 == 0;
        boolean firstOnPlay = false;
        StringBuilder games = new StringBuilder();
        for (int k = 1; k <= MAX_GAMES && winsA < 2 && winsB < 2; k++) {
            boolean aOnPlay = aChooses ? a.choosesPlay : !b.choosesPlay;
            if (k == 1) firstOnPlay = aOnPlay;
            Deck da = k == 1 ? a.game1 : aOnPlay ? a.onPlay : a.onDraw;
            Deck db = k == 1 ? b.game1 : aOnPlay ? b.onDraw : b.onPlay;
            // the id names the trace file: match 12, game 3 is game_123.log
            String line = MatchupRunner.playOne(da, db, aOnPlay, timeout, mc, mi * 10 + k);
            games.append(k == 1 ? "" : ",").append("{\"g\":").append(k).append(",\"chooser\":\"")
                    .append(aChooses ? "A" : "B").append("\",").append(line.substring(1));
            turns += Math.max(0, Integer.parseInt(find(TURNS, line)));
            ms += Long.parseLong(find(MS, line));
            if (!"ok".equals(find(STATUS, line))) status = find(STATUS, line);
            String w = find(WINNER, line);
            if ("A".equals(w)) {
                winsA++;
                aChooses = false;
            } else if ("B".equals(w)) {
                winsB++;
                aChooses = true;
            }
        }
        String winner = winsA > winsB ? "A" : winsB > winsA ? "B" : "draw";
        return String.format(Locale.ROOT,
                "{\"game\":%d,\"a_on_play\":%b,\"winner\":\"%s\",\"wins_a\":%d,\"wins_b\":%d,\"turns\":%d,\"ms\":%d,\"status\":\"%s\",\"games\":[%s]}",
                mi, firstOnPlay, winner, winsA, winsB, turns, ms, status, games);
    }

    static String find(Pattern p, String s) {
        Matcher m = p.matcher(s);
        if (!m.find()) throw new IllegalStateException("no " + p + " in " + s);
        return m.group(1);
    }
}
