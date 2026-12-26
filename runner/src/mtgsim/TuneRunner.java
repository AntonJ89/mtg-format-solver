package mtgsim;

import java.io.BufferedReader;
import java.io.File;
import java.io.InputStreamReader;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.*;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;

import com.google.common.eventbus.Subscribe;

import forge.GuiDesktop;
import forge.ai.LobbyPlayerAi;
import forge.ai.PlayerControllerAi;
import forge.deck.Deck;
import forge.deck.io.DeckSerializer;
import forge.game.*;
import forge.game.card.Card;
import forge.game.card.CardCollection;
import forge.game.card.CardCollectionView;
import forge.game.event.GameEventCardChangeZone;
import forge.game.player.Player;
import forge.game.player.RegisteredPlayer;
import forge.game.zone.ZoneType;
import forge.gui.GuiBase;
import forge.model.FModel;
import forge.player.GamePlayerUtil;
import forge.util.MyRandom;
import forge.view.TimeLimitedCodeBlock;

/**
 * Long-lived worker for tuning/tune.py. Reads one game per stdin line, tab separated:
 *   id  deckA.dck  slots.txt  deckB.dck  seed  aOnPlay(0|1)  timeoutSec
 * and answers with one line on stdout starting with "RESULT\t" followed by JSON.
 *
 * slots.txt lists deck A's main deck one card per line. A game's opening shuffle permutes slots, not cards,
 * so two decks that differ only in slot 17 get the same draws from the same seed except where slot 17 turns up.
 * "seen" in the answer is the slots whose card ever left the library, including hands that were mulliganed away.
 */
public class TuneRunner {
    private static final Map<String, Deck> DECKS = new HashMap<>();
    private static final Map<String, List<String>> SLOTS = new HashMap<>();

    /** Deck A's AI: the stock AI, except that the first shuffle starts from slot order. */
    static final class SlotPlayer extends LobbyPlayerAi {
        final List<String> slots;
        final long shuffleSeed;
        final Map<Integer, Integer> slotOfCard = new HashMap<>();

        SlotPlayer(String name, LobbyPlayerAi stock, List<String> slots, long shuffleSeed) {
            super(name, null);
            setAiProfile(stock.getAiProfile());
            this.slots = slots;
            this.shuffleSeed = shuffleSeed;
        }

        @Override
        public Player createIngamePlayer(Game game, int id) {
            Player p = new Player(getName(), game, id);
            PlayerControllerAi c = new PlayerControllerAi(game, p, this) {
                private boolean dealt = false;

                @Override
                public CardCollectionView cheatShuffle(CardCollectionView list) {
                    if (dealt) return super.cheatShuffle(list);
                    dealt = true;
                    return new CardCollection(deal(list));
                }
            };
            c.getAi().setUseSimulation(null);
            p.setFirstController(c);
            return p;
        }

        private List<Card> deal(CardCollectionView library) {
            Map<String, Deque<Card>> byName = new HashMap<>();
            List<Card> cards = new ArrayList<>();
            for (Card c : library) cards.add(c);
            cards.sort(Comparator.comparingInt(Card::getId));
            for (Card c : cards) byName.computeIfAbsent(c.getPaperCard().getName(), k -> new ArrayDeque<>()).add(c);
            List<Card> ordered = new ArrayList<>();
            for (int i = 0; i < slots.size(); i++) {
                Deque<Card> q = byName.get(slots.get(i));
                if (q == null || q.isEmpty()) throw new IllegalStateException("slot card not in library: " + slots.get(i));
                Card c = q.poll();
                slotOfCard.put(c.getId(), i);
                ordered.add(c);
            }
            if (ordered.size() != cards.size()) throw new IllegalStateException("slots " + ordered.size() + " != library " + cards.size());
            Collections.shuffle(ordered, new Random(shuffleSeed));
            return ordered;
        }
    }

    static final class SeenTracker {
        final Set<Integer> ids = Collections.synchronizedSet(new HashSet<>());

        @Subscribe
        public void onMove(GameEventCardChangeZone e) {
            if (e.card() != null && e.from() != null && e.from().zoneType() == ZoneType.Library) ids.add(e.card().getId());
        }
    }

    public static void main(String[] args) throws Exception {
        PrintStream out = new PrintStream(System.out, true, StandardCharsets.UTF_8);
        System.setOut(System.err); // engine chatter goes to the log, stdout carries results only
        GuiBase.setInterface(new GuiDesktop());
        FModel.initialize(null, null);
        out.println("READY");
        BufferedReader in = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
        for (String line; (line = in.readLine()) != null; ) {
            String[] f = line.split("\t");
            out.println("RESULT\t" + play(f[0], f[1], f[2], f[3], Long.parseLong(f[4]), "1".equals(f[5]), Integer.parseInt(f[6])));
        }
        System.exit(0);
    }

    private static Deck deck(String path) {
        return DECKS.computeIfAbsent(path, p -> {
            Deck d = DeckSerializer.fromFile(new File(p));
            if (d == null) throw new IllegalStateException("could not load " + p);
            return d;
        });
    }

    private static List<String> slots(String path) {
        return SLOTS.computeIfAbsent(path, p -> {
            try {
                return Files.readAllLines(new File(p).toPath(), StandardCharsets.UTF_8);
            } catch (java.io.IOException e) {
                throw new IllegalStateException(e);
            }
        });
    }

    private static String play(String id, String pathA, String slotPath, String pathB, long seed, boolean aOnPlay, int timeout) {
        String status = "ok", err = "", winner = "draw";
        int turns = -1;
        long t0 = System.nanoTime();
        SeenTracker seen = new SeenTracker();
        SlotPlayer sp = null;
        try {
            MyRandom.setRandom(new Random(seed));
            GameRules rules = new GameRules(GameType.Constructed);
            rules.setAppliedVariants(EnumSet.of(GameType.Constructed));
            rules.setGamesPerMatch(1);
            rules.setSimTimeout(timeout);
            rules.setForcedStartingPlayer(aOnPlay ? 0 : 1);
            sp = new SlotPlayer("A", (LobbyPlayerAi) GamePlayerUtil.createAiPlayer("A", 0), slots(slotPath), seed * 31 + 7);
            RegisteredPlayer ra = new RegisteredPlayer(deck(pathA));
            ra.setPlayer(sp);
            RegisteredPlayer rb = new RegisteredPlayer(deck(pathB));
            rb.setPlayer(GamePlayerUtil.createAiPlayer("B", 1));
            Match match = new Match(rules, List.of(ra, rb), "tune");
            final Game g = match.createGame();
            g.setNoGUIUser();
            g.subscribeToEvents(seen);
            try {
                TimeLimitedCodeBlock.runWithTimeout(() -> match.startGame(g), timeout, TimeUnit.SECONDS);
            } catch (TimeoutException e) {
                status = "timeout";
            } finally {
                if (!g.isGameOver()) g.setGameOver(GameEndReason.Draw);
            }
            GameOutcome o = g.getOutcome();
            if (status.equals("ok") && o != null) {
                if (!o.isDraw()) winner = o.isWinner(ra) ? "A" : "B";
                turns = o.getLastTurnNumber();
            }
        } catch (Throwable e) {
            status = "error";
            err = String.valueOf(e).replaceAll("[\\\\\"\\p{Cntrl}]", "'");
            e.printStackTrace();
        }
        TreeSet<Integer> slotsSeen = new TreeSet<>();
        if (sp != null) {
            for (Integer cid : new ArrayList<>(seen.ids)) {
                Integer s = sp.slotOfCard.get(cid);
                if (s != null) slotsSeen.add(s);
            }
        }
        return String.format(Locale.ROOT, "{\"id\":%s,\"winner\":\"%s\",\"turns\":%d,\"ms\":%d,\"status\":\"%s\",\"seen\":%s,\"error\":\"%s\"}",
                id, winner, turns, (System.nanoTime() - t0) / 1_000_000, status, slotsSeen, err);
    }
}
