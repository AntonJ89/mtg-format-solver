package mtgsim;

import java.io.IOException;
import java.net.StandardProtocolFamily;
import java.net.UnixDomainSocketAddress;
import java.nio.ByteBuffer;
import java.nio.channels.Channels;
import java.nio.channels.ServerSocketChannel;
import java.nio.channels.SocketChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * One Forge process that plays the games of many runs, started by forge_server.py. The first games of a fresh JVM
 * are several times slower than later ones, so sharing one JVM between all cores and all matchups saves that cost.
 *
 * Args: socketPath threads. Every connection to the Unix socket is one job: a line of tab separated fields,
 *   MatchupRunner|MatchRunner  traceDir (may be empty)  the runner's arguments...
 * answered with "OK" or "ERR message" when the job is finished. At most {@code threads} jobs run at a time, in the
 * order they arrived. The server stops when its stdin is closed, so it never outlives the script that started it.
 */
public class SimServer {
    public static void main(String[] args) throws Exception {
        MatchupRunner.init();
        ExecutorService workers = Executors.newFixedThreadPool(Integer.parseInt(args[1]));
        Thread watchdog = new Thread(() -> {
            try {
                while (System.in.read() >= 0) { }
            } catch (IOException ignored) {
            }
            System.exit(0);
        });
        watchdog.setDaemon(true);
        watchdog.start();

        try (ServerSocketChannel server = ServerSocketChannel.open(StandardProtocolFamily.UNIX)) {
            // the socket gets its real name only once connections are accepted
            Path socket = Path.of(args[0]), starting = Path.of(args[0] + ".starting");
            server.bind(UnixDomainSocketAddress.of(starting), 1024);
            Files.move(starting, socket);
            while (true) {
                SocketChannel client = server.accept();
                workers.execute(() -> serve(client));
            }
        }
    }

    private static void serve(SocketChannel client) {
        try (client) {
            String[] f = readLine(client).split("\t", -1);
            String answer = "OK";
            try {
                String[] args = Arrays.copyOfRange(f, 2, f.length);
                MatchupRunner.TRACE_DIR.set(f[1]);
                switch (f[0]) {
                    case "MatchupRunner" -> MatchupRunner.run(args);
                    case "MatchRunner" -> MatchRunner.run(args);
                    default -> throw new IllegalArgumentException("unknown runner " + f[0]);
                }
            } catch (Throwable e) {
                e.printStackTrace();
                answer = "ERR " + String.valueOf(e).replace('\n', ' ');
            }
            client.write(ByteBuffer.wrap((answer + "\n").getBytes(StandardCharsets.UTF_8)));
        } catch (IOException e) {
            e.printStackTrace(); // the client went away
        }
    }

    private static String readLine(SocketChannel client) throws IOException {
        StringBuilder sb = new StringBuilder();
        java.io.Reader in = Channels.newReader(client, StandardCharsets.UTF_8);
        for (int c; (c = in.read()) >= 0 && c != '\n'; ) sb.append((char) c);
        return sb.toString();
    }
}
