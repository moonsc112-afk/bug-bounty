import java.io.FileInputStream;
import java.io.ObjectInputStream;

/**
 * Local lab consumer for generated payloads.
 * Run only against files produced by this harness.
 */
public class Vuln {
    public static void main(String[] args) throws Exception {
        if (args.length != 1) {
            System.err.println("usage: java Vuln <payload.bin>");
            System.exit(2);
        }
        try (ObjectInputStream in = new ObjectInputStream(new FileInputStream(args[0]))) {
            Object obj = in.readObject();
            System.out.println("[harness] deserialized " + obj.getClass().getName());
        }
    }
}
