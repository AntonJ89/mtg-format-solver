package mtgsim;

import java.io.*;
import java.util.*;
import java.util.concurrent.TimeUnit;

import forge.ai.AiController;
import forge.ai.PlayerControllerAi;
import forge.ai.simulation.FlatMonteCarloPicker;
import forge.deck.Deck;
import forge.deck.io.DeckSerializer;
import forge.game.*;
import forge.game.card.*;
import forge.game.combat.Combat;
import forge.game.phase.PhaseType;
import forge.game.player.*;
import forge.game.spellability.*;
import forge.game.zone.ZoneType;
import forge.player.GamePlayerUtil;
import forge.util.GameScope;
import forge.util.MyRandom;

/**
 * Dumps the decisions of deck A's AI as positions with a closed list of options, or (second pass, same seed, so the
 * same game) plays each option of the listed decisions on to the end of the game with fresh hidden cards every time.
 * Args: dump deckA deckB pair games seed out.jsonl | roll deckA deckB pair game seed out.jsonl samples firstSample id,id,...
 */
public class PositionRunner {
    static String esc(String s) {
        return "\"" + s.replace("\\", "\\\\").replace("\"", "\\\"").replace("\r", "").replace("\n", "\\n") + "\"";
    }

    public static void main(String[] a) throws Exception {
        MatchupRunner.init();
        if (a[0].equals("queue")) { // queue jobs.txt outDir threads : one replay per line "deckA deckB pair game seed samples first id"
            java.util.concurrent.ConcurrentLinkedQueue<String> q = new java.util.concurrent.ConcurrentLinkedQueue<>(java.nio.file.Files.readAllLines(new File(a[1]).toPath()));
            List<Thread> ts = new ArrayList<>();
            for (int t = 0; t < Integer.parseInt(a[3]); t++) {
                Thread th = new Thread(null, () -> {
                    for (String l; (l = q.poll()) != null; ) {
                        String[] j = l.trim().split(" ");
                        try (PrintWriter o = new PrintWriter(new FileWriter(a[2] + "/" + j[7] + "_" + j[6] + ".jsonl"), true)) {
                            play(DeckSerializer.fromFile(new File(j[0])), DeckSerializer.fromFile(new File(j[1])), j[2], Integer.parseInt(j[3]), Long.parseLong(j[4]), o,
                                    new HashSet<>(List.of(j[7])), Integer.parseInt(j[5]), Integer.parseInt(j[6]));
                        } catch (Throwable e) { System.err.println(l + " " + e); }
                    }
                }, "Game-w" + t, 512L << 20);
                th.start(); ts.add(th);
            }
            for (Thread t : ts) t.join();
            System.exit(0);
        }
        Deck da = DeckSerializer.fromFile(new File(a[1])), db = DeckSerializer.fromFile(new File(a[2]));
        PrintWriter out = new PrintWriter(new FileWriter(a[6], true), true);
        if (a[0].equals("dump")) {
            for (int i = 0; i < Integer.parseInt(a[4]); i++) play(da, db, a[3], i, Long.parseLong(a[5]), out, null, 0, 0);
        } else {
            Map<String, Integer> done = new HashMap<>();
            play(da, db, a[3], Integer.parseInt(a[4]), Long.parseLong(a[5]), out, new HashSet<>(Arrays.asList(a[9].split(","))),
                    Integer.parseInt(a[7]), Integer.parseInt(a[8]));
        }
        out.close();
        System.exit(0);
    }

    static final boolean free = "1".equals(System.getenv("POSITION_FREE"));

    static void play(Deck da, Deck db, String pair, int gi, long seed, PrintWriter out, Set<String> want, int samples, int first) {
        GameScope.isolate();
        MyRandom.setRandom(new Random(seed * 7919 + gi));
        GameRules rules = new GameRules(GameType.Constructed);
        rules.setAppliedVariants(EnumSet.of(GameType.Constructed));
        rules.setGamesPerMatch(1);
        rules.setSimTimeout(100000);
        rules.setForcedStartingPlayer(gi % 2);
        RegisteredPlayer ra = new RegisteredPlayer(da), rb = new RegisteredPlayer(db);
        ra.setPlayer(GamePlayerUtil.createAiPlayer("ME", 0));
        rb.setPlayer(GamePlayerUtil.createAiPlayer("OPP", 1));
        Match match = new Match(rules, List.of(ra, rb), "sim");
        Game g = match.createGame();
        g.setNoGUIUser();
        g.AI_FLAT_MONTE_CARLO = false;
        g.AI_TIMEOUT = 1000000;
        for (Player p : g.getRegisteredPlayers()) {
            if (p.getRegisteredPlayer() != ra) continue;
            AiController ai = ((PlayerControllerAi) p.getController()).getAi();
            ai.setFlatMonteCarloOverride(true);
            ai.setFlatMonteCarloMaxOverride(true);
            ai.setFlatMonteCarloTuning(cfg -> {
                cfg.deepTurns = 60;
                cfg.searchBlocks = true;
                cfg.considerHolding = true;
                cfg.maxCandidates = 6;
                cfg.extraCandidates = 5;
                cfg.budgetNanos = TimeUnit.HOURS.toNanos(1);
                cfg.turnBudgetNanos = TimeUnit.HOURS.toNanos(10);
            });
        }
        int[] n = {0};
        FlatMonteCarloPicker.PROBE.set((player, mode, opts, roll) -> {
            String id = pair + "-g" + gi + "-d" + (n[0]++);
            if (want != null && !want.contains(id)) return;
            String pos = position(g, player, mode.name(), opts);
            if (want == null) {
                out.println("{\"id\":" + esc(id) + ",\"hash\":" + pos.hashCode() + "," + pos + "}");
                return;
            }
            StringBuilder sb = new StringBuilder("{\"id\":" + esc(id) + ",\"hash\":" + pos.hashCode() + ",\"first\":" + first + ",\"wins\":[");
            long t0 = System.nanoTime();
            // "free": only the playout in which Forge's rules go on by themselves
            for (int o = free ? -1 : 0; o < (free ? 0 : opts.size()); o++) {
                sb.append(o <= 0 ? "[" : ",[");
                for (int s = 0; s < samples; s++) {
                    Double v = roll.apply(o, 1000003L * (first + s) + 17);
                    sb.append(s == 0 ? "" : ",").append(v == null ? "null" : v.toString());
                }
                sb.append("]");
            }
            out.println(sb + "],\"sec\":" + (System.nanoTime() - t0) / 1000000000L + "}");
            want.remove(id);
            if (want.isEmpty()) {
                throw new Error("done");
            }
        });
        try {
            match.startGame(g);
        } catch (Throwable t) {
            if (!"done".equals(t.getMessage())) System.err.println(pair + " g" + gi + ": " + t);
        } finally {
            FlatMonteCarloPicker.PROBE.remove();
        }
    }

    static String name(Card c) {
        return c.getName() + "#" + c.getId();
    }

    static String option(Object[] o, String mode) {
        SpellAbility sa = (SpellAbility) o[0];
        if (o[3] != null) {
            Map<?, ?> m = (Map<?, ?>) o[3];
            if (m.isEmpty()) return "No blocks";
            StringBuilder sb = new StringBuilder("Block:");
            m.forEach((b, at) -> sb.append(" ").append(name((Card) b)).append(" blocks ").append(name((Card) at)).append(";"));
            return sb.toString();
        }
        if (o[2] != null) {
            Map<?, ?> m = (Map<?, ?>) o[2];
            if (m.isEmpty()) return "Do not attack";
            StringBuilder sb = new StringBuilder("Attack with:");
            m.keySet().forEach(c -> sb.append(" ").append(name((Card) c)).append(";"));
            return sb.toString();
        }
        if ((Boolean) o[4]) return mode.equals("MAIN") ? "Cast nothing more this turn and keep the mana open (attack as usual)" : "Pass (do nothing now)";
        StringBuilder sb = new StringBuilder(sa.isLandAbility() ? "Play land " : sa.isSpell() ? "Cast " : "Activate ");
        sb.append(name(sa.getHostCard())).append(" [").append(sa).append("]");
        if (o[1] != null) {
            sb.append(" aimed at ").append(o[1] instanceof Card ? name((Card) o[1]) : o[1]);
        } else {
            for (SpellAbility s = sa; s != null; s = s.getSubAbility())
                if (s.usesTargeting() && s.getTargets() != null && !s.getTargets().isEmpty()) {
                    sb.append(" aimed at");
                    for (GameObject t : s.getTargets()) sb.append(" ").append(t instanceof Card ? name((Card) t) : String.valueOf(t)).append(";");
                }
        }
        return sb.toString();
    }

    static String cards(CardCollectionView cs, boolean plain) {
        StringBuilder sb = new StringBuilder();
        for (Card c : cs) {
            if (sb.length() > 0) sb.append("; ");
            if (c.isFaceDown()) { sb.append("face-down card"); continue; }
            sb.append(name(c));
            if (plain) continue;
            if (c.isCreature()) sb.append(" ").append(c.getNetPower()).append("/").append(c.getNetToughness());
            List<String> f = new ArrayList<>();
            if (c.isToken()) f.add("token");
            if (c.isTapped()) f.add("tapped");
            if (c.isCreature() && c.isSick()) f.add("summoning sick");
            if (c.getDamage() > 0) f.add("damage " + c.getDamage());
            c.getCounters().entrySet().forEach(e -> f.add(e.getElement().getName() + " x" + e.getCount()));
            if (c.isEnchanted() || c.isEquipped()) c.getAttachedCards().forEach(x -> f.add("has " + x.getName()));
            if (!f.isEmpty()) sb.append(" (").append(String.join(", ", f)).append(")");
        }
        return sb.length() == 0 ? "none" : sb.toString();
    }

    static String position(Game g, Player me, String mode, List<Object[]> opts) {
        Player opp = me.getWeakestOpponent();
        List<String> l = new ArrayList<>();
        boolean mine = g.getPhaseHandler().isPlayerTurn(me);
        l.add("Turn " + g.getPhaseHandler().getTurn() + " of the game (both players' turns counted), " + (mine ? "YOUR" : "OPPONENT'S") + " turn, phase: "
                + g.getPhaseHandler().getPhase() + ". You were " + (g.getStartingPlayer() == me ? "on the play." : "on the draw."));
        l.add("Life: you " + me.getLife() + ", opponent " + opp.getLife() + ". Library: you " + me.getCardsIn(ZoneType.Library).size() + ", opponent "
                + opp.getCardsIn(ZoneType.Library).size() + ". Land drops you made this turn: " + me.getLandsPlayedThisTurn() + ".");
        l.add("Your hand: " + cards(me.getCardsIn(ZoneType.Hand), true));
        l.add("Opponent's hand: " + opp.getCardsIn(ZoneType.Hand).size() + " cards (hidden)");
        for (Player p : List.of(me, opp)) {
            String w = p == me ? "Your" : "Opponent's";
            CardCollectionView bf = p.getCardsIn(ZoneType.Battlefield);
            l.add(w + " creatures: " + cards(CardLists.filter(bf, Card::isCreature), false));
            l.add(w + " lands: " + cards(CardLists.filter(bf, c -> c.isLand() && !c.isCreature()), false));
            l.add(w + " other permanents: " + cards(CardLists.filter(bf, c -> !c.isLand() && !c.isCreature()), false));
            l.add(w + " graveyard: " + cards(p.getCardsIn(ZoneType.Graveyard), true));
            if (!p.getCardsIn(ZoneType.Exile).isEmpty()) l.add(w + " exile: " + cards(p.getCardsIn(ZoneType.Exile), true));
        }
        if (!g.getStack().isEmpty()) {
            StringBuilder sb = new StringBuilder("On the stack (top first): ");
            for (SpellAbilityStackInstance si : g.getStack()) sb.append(si.getActivatingPlayer() == me ? "YOURS: " : "OPPONENT'S: ").append(si.getStackDescription()).append(" | ");
            l.add(sb.toString());
        }
        Combat c = g.getCombat();
        if (c != null && !c.getAttackers().isEmpty() && !mode.equals("ATTACK")) {
            StringBuilder sb = new StringBuilder("Combat: ");
            for (Card at : c.getAttackers()) {
                sb.append(name(at)).append(" attacks ").append(c.getDefenderByAttacker(at) == me ? "you" : String.valueOf(c.getDefenderByAttacker(at)));
                if (!mode.equals("BLOCK") && !c.getBlockers(at).isEmpty()) sb.append(", blocked by ").append(cards(c.getBlockers(at), true));
                sb.append("; ");
            }
            l.add(sb.toString());
        }
        StringBuilder sb = new StringBuilder("\"mode\":\"" + mode + "\",\"turn\":" + g.getPhaseHandler().getTurn() + ",\"mine\":" + mine + ",\"text\":" + esc(String.join("\n", l)) + ",\"options\":[");
        for (int i = 0; i < opts.size(); i++) sb.append(i == 0 ? "" : ",").append(esc(option(opts.get(i), mode)));
        return sb.append("]").toString();
    }
}
