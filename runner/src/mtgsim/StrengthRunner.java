package mtgsim;

import java.io.BufferedReader;
import java.io.File;
import java.io.InputStreamReader;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;
import java.util.Random;

import forge.GuiDesktop;
import forge.deck.Deck;
import forge.deck.io.DeckSerializer;
import forge.gui.GuiBase;
import forge.model.FModel;
import forge.util.MyRandom;

/**
 * Long-lived worker for tools/strength_test.py: the searches are limited by time, so games should be played by a JVM
 * that is already warm. Reads one game per stdin line, tab separated:
 *   deckA.dck  deckB.dck  playerA  playerB  gameIndex  seed  timeoutSec        (players: see {@link PlayerSpec})
 * and answers with one line on stdout, "RESULT\t" and the JSON of {@link MatchupRunner#playOne}. A plays first in even
 * games. The same index and seed give the same opening shuffles whoever plays.
 */
public class StrengthRunner {
    private static final Map<String, Deck> DECKS = new HashMap<>();

    public static void main(String[] args) throws Exception {
        PrintStream out = new PrintStream(System.out, true, StandardCharsets.UTF_8);
        System.setOut(System.err); // engine chatter goes to the log, stdout carries results only
        GuiBase.setInterface(new GuiDesktop());
        FModel.initialize(null, null);
        BufferedReader in = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
        for (String line; (line = in.readLine()) != null; ) {
            String[] f = line.split("\t");
            String[] players = {f[2], f[3]};
            for (String p : players) PlayerSpec.validate(p);
            int index = Integer.parseInt(f[4]);
            MyRandom.setRandom(new Random(Long.parseLong(f[5]) * 1_000_003L + index));
            out.println("RESULT\t" + MatchupRunner.playOne(deck(f[0]), deck(f[1]), index % 2 == 0,
                    Integer.parseInt(f[6]), null, index, players));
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
}
