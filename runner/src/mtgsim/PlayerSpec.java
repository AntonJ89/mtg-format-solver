package mtgsim;

import java.util.Set;
import java.util.concurrent.TimeUnit;

import forge.ai.AIOption;
import forge.ai.AiController;
import forge.ai.PlayerControllerAi;
import forge.ai.simulation.FlatMonteCarloPicker;
import forge.game.player.Player;

/**
 * How strong one player's AI is, so that two strengths can meet in one game:
 *   default   Forge's rule-based AI (also: off)
 *   mc        Forge's Monte Carlo search, normal strength
 *   max       Forge's Monte Carlo search, full strength
 *   hybrid, full   Forge's older simulation search
 *   deep[:key=value,...]   full strength, and every sample is played on for several turns by both players
 *       turns  further turns to play (default 4)      pct     share of the value from the end of the playout (25)
 *       ms     time for one decision (3000)           turnms  time for one turn (12000)
 *       rounds samples per line, at most (28)         cands   lines compared, at most (8)
 *       blocks 1 = compare other blocks too (0)
 *       extra  plays added that the rules turned down (5)     z   standard errors needed to overrule the rules (0)
 */
final class PlayerSpec {
    private static final Set<String> NAMES = Set.of("default", "off", "mc", "max", "hybrid", "full");

    private PlayerSpec() {
    }

    /** Checks a spec before any game is played, so a typo stops the run instead of quietly playing the default. */
    static void validate(String spec) {
        if (spec.startsWith("deep")) {
            tuning(spec);
        } else if (!NAMES.contains(spec)) {
            throw new IllegalArgumentException("unknown player: " + spec);
        }
    }

    static void apply(Player p, String spec) {
        validate(spec);
        AiController ai = ((PlayerControllerAi) p.getController()).getAi();
        if (spec.equals("hybrid") || spec.equals("full")) {
            ai.setUseSimulation(spec.equals("full") ? AIOption.USE_FULL_SIMULATION : AIOption.USE_HYBRID_SIMULATION);
            return;
        }
        ai.setFlatMonteCarloOverride(!spec.equals("default") && !spec.equals("off"));
        if (spec.equals("max")) ai.setFlatMonteCarloMaxOverride(true);
        if (spec.startsWith("deep")) {
            ai.setFlatMonteCarloMaxOverride(true);
            ai.setFlatMonteCarloTuning(tuning(spec));
        }
    }

    private static java.util.function.Consumer<FlatMonteCarloPicker.Config> tuning(String spec) {
        int turns = 4, pct = 25, ms = 3000, turnMs = 12000, rounds = 28, cands = 8, extra = 5;
        double z = 0;
        boolean blocks = false;
        if (!spec.equals("deep")) {
            if (!spec.startsWith("deep:")) throw new IllegalArgumentException("unknown player: " + spec);
            for (String kv : spec.substring(5).split(",")) {
                String[] p = kv.split("=", 2);
                if (p.length != 2) throw new IllegalArgumentException("expected key=value in " + spec);
                switch (p[0]) {
                    case "turns": turns = Integer.parseInt(p[1]); break;
                    case "pct": pct = Integer.parseInt(p[1]); break;
                    case "ms": ms = Integer.parseInt(p[1]); break;
                    case "turnms": turnMs = Integer.parseInt(p[1]); break;
                    case "rounds": rounds = Integer.parseInt(p[1]); break;
                    case "cands": cands = Integer.parseInt(p[1]); break;
                    case "extra": extra = Integer.parseInt(p[1]); break;
                    case "blocks": blocks = "1".equals(p[1]); break;
                    case "z": z = Double.parseDouble(p[1]); break;
                    default: throw new IllegalArgumentException("unknown setting " + p[0] + " in " + spec);
                }
            }
        }
        final int fTurns = turns, fPct = pct, fMs = ms, fTurnMs = turnMs, fRounds = rounds, fCands = cands, fExtra = extra;
        final double fZ = z;
        final boolean fBlocks = blocks;
        return cfg -> {
            cfg.deepTurns = fTurns;
            cfg.searchBlocks = fBlocks;
            cfg.deepPercent = fPct;
            cfg.deepOverrideZ = fZ;
            cfg.maxCandidates = fCands;
            cfg.extraCandidates = fExtra;
            cfg.rolloutsPerCandidate = Math.max(2, fRounds / 2);
            cfg.extraRounds = fRounds - cfg.rolloutsPerCandidate;
            cfg.budgetNanos = TimeUnit.MILLISECONDS.toNanos(fMs);
            cfg.turnBudgetNanos = TimeUnit.MILLISECONDS.toNanos(fTurnMs);
        };
    }
}
