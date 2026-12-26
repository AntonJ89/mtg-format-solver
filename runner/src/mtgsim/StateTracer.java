package mtgsim;

import com.google.common.eventbus.Subscribe;

import forge.game.Game;
import forge.game.GameLogEntryType;
import forge.game.card.Card;
import forge.game.event.GameEventAttackersDeclared;
import forge.game.event.GameEventTurnPhase;
import forge.game.phase.PhaseType;
import forge.game.player.Player;
import forge.game.zone.ZoneType;

/**
 * Writes both players' life, hand, board and untapped lands into the game log at the start of each main phase 1,
 * when attackers are declared and at each end step, so tools/misplays.py can judge what the AI could have done.
 *
 * STATE|when|player|life|untapped lands/lands|hand card;...|name p/t flags;...|other permanents;...
 * Flags: T tapped, S summoning sick, D damaged by n.
 */
public class StateTracer {
    private final Game game;

    public StateTracer(Game game) {
        this.game = game;
    }

    @Subscribe
    public void onPhase(GameEventTurnPhase e) {
        if (e.phase() == PhaseType.MAIN1) dump("main1");
        else if (e.phase() == PhaseType.END_OF_TURN) dump("end");
    }

    @Subscribe
    public void onAttack(GameEventAttackersDeclared e) {
        dump("attack");
    }

    private void dump(String when) {
        for (Player p : game.getRegisteredPlayers()) {
            StringBuilder hand = new StringBuilder(), creatures = new StringBuilder(), other = new StringBuilder();
            for (Card c : p.getCardsIn(ZoneType.Hand)) hand.append(c.getName()).append(';');
            int lands = 0, open = 0;
            for (Card c : p.getCardsIn(ZoneType.Battlefield)) {
                if (c.isCreature()) {
                    creatures.append(c.getName()).append('#').append(c.getId()).append(' ')
                            .append(c.getNetPower()).append('/').append(c.getNetToughness());
                    if (c.isTapped()) creatures.append(" T");
                    if (c.isSick()) creatures.append(" S");
                    if (c.getDamage() > 0) creatures.append(" D").append(c.getDamage());
                    creatures.append(';');
                }
                if (c.isLand()) {
                    lands++;
                    if (c.isUntapped()) open++;
                } else if (!c.isCreature()) {
                    other.append(c.getName()).append(c.isTapped() ? " T" : "").append(';');
                }
            }
            game.getGameLog().add(GameLogEntryType.INFORMATION, String.join("|", "STATE", when, p.getName(),
                    String.valueOf(p.getLife()), open + "/" + lands, hand, creatures, other));
        }
    }
}
