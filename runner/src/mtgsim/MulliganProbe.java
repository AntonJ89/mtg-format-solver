package mtgsim;

import java.io.File;
import java.util.*;

import forge.GuiDesktop;
import forge.deck.Deck;
import forge.deck.io.DeckSerializer;
import forge.game.*;
import forge.game.card.Card;
import forge.game.player.Player;
import forge.game.player.RegisteredPlayer;
import forge.game.zone.ZoneType;
import forge.gui.GuiBase;
import forge.model.FModel;
import forge.player.GamePlayerUtil;
import forge.util.MyRandom;

/**
 * Asks Forge's AI whether it keeps random opening 7s of a deck (on the play), and prints the keep rate by land count
 * plus a sample of rejected hands. Args: deck.dck hands [seed] [mc:on|off]
 */
public class MulliganProbe {
    public static void main(String[] args) throws Exception {
        File f = new File(args[0]);
        int hands = Integer.parseInt(args[1]);
        long seed = args.length > 2 ? Long.parseLong(args[2]) : 1;
        Boolean mc = args.length > 3 ? "on".equals(args[3]) : null;
        GuiBase.setInterface(new GuiDesktop());
        FModel.initialize(null, null);
        MyRandom.setRandom(new Random(seed));
        Deck d = DeckSerializer.fromFile(f);

        GameRules rules = new GameRules(GameType.Constructed);
        rules.setAppliedVariants(EnumSet.of(GameType.Constructed));
        rules.setGamesPerMatch(1);
        rules.setForcedStartingPlayer(0);
        RegisteredPlayer ra = new RegisteredPlayer(d);
        ra.setPlayer(GamePlayerUtil.createAiPlayer("A", 0));
        RegisteredPlayer rb = new RegisteredPlayer(d);
        rb.setPlayer(GamePlayerUtil.createAiPlayer("B", 1));
        Match match = new Match(rules, List.of(ra, rb), "probe");
        Game g = match.createGame();
        g.setNoGUIUser();
        if (mc != null) g.AI_FLAT_MONTE_CARLO = mc;

        int[] keep = new int[8], seen = new int[8];
        List<String> rejected = new ArrayList<>();
        try {
            match.startGame(g, () -> {
                Player p = g.getPlayers().get(0);
                System.out.println("PLAN " + ((forge.ai.PlayerControllerAi) p.getController()).getAi().deckPlan(p));
                for (int i = 0; i < hands; i++) {
                    for (Card c : new ArrayList<>(p.getCardsIn(ZoneType.Hand))) {
                        g.getAction().moveToLibrary(c, null, null);
                    }
                    p.shuffle(null);
                    p.drawCards(7);
                    List<Card> h = new ArrayList<>(p.getCardsIn(ZoneType.Hand));
                    int lands = (int) h.stream().filter(Card::isLand).count();
                    boolean k = p.getController().mulliganKeepHand(p, 0);
                    seen[lands]++;
                    if (k) keep[lands]++;
                    else if (rejected.size() < 25) {
                        StringBuilder sb = new StringBuilder();
                        for (Card c : h) sb.append(c.getName()).append(" | ");
                        forge.ai.AiController ai = ((forge.ai.PlayerControllerAi) p.getController()).getAi();
                        rejected.add(lands + " lands: " + sb + " :: " + forge.ai.simulation.OpeningHand.explain(
                                p, p.getCardsIn(ZoneType.Hand), true, ai.deckPlan(p)));
                    }
                }
                throw new RuntimeException("probe done");
            });
        } catch (RuntimeException e) {
            if (!"probe done".equals(e.getMessage())) throw e;
        }
        int tk = 0, ts = 0;
        for (int l = 0; l < 8; l++) {
            if (seen[l] == 0) continue;
            tk += keep[l]; ts += seen[l];
            System.out.printf(Locale.ROOT, "lands=%d hands=%d keep=%.0f%%%n", l, seen[l], 100.0 * keep[l] / seen[l]);
        }
        System.out.printf(Locale.ROOT, "TOTAL keep7 %.1f%% of %d%n", 100.0 * tk / ts, ts);
        for (String r : rejected) System.out.println("REJECT " + r);
        System.exit(0);
    }
}
