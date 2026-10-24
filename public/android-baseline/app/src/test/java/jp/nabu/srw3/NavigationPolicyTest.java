package jp.nabu.srw3;

/** Executes production gates over focused modeled callback sequences, not Android UI. */
public final class NavigationPolicyTest {
    private static int checks;
    static void expect(boolean actual, boolean expected) {
        checks++; if (actual != expected) throw new AssertionError("gate " + checks);
    }
    public static void main(String[] args) {
        boolean menu = false, export = false, leaving = false, destroyed = false;
        expect(NavigationPolicy.canResume(menu, export, leaving, destroyed), true);
        menu = true; // menu pause
        expect(NavigationPolicy.canResume(menu, export, leaving, destroyed), false);
        // Confirmation replaces menu before old dialog dismissal: menu remains non-null.
        expect(NavigationPolicy.canResume(menu, export, leaving, destroyed), false);
        menu = false; // cancel confirmation/dismiss: resume
        expect(NavigationPolicy.canResume(menu, export, leaving, destroyed), true);
        menu = true; export = true; menu = false; // SAF starts, old menu dismisses
        expect(NavigationPolicy.canResume(menu, export, leaving, destroyed), false);
        // onResume before SAF result cannot resume native thread.
        expect(NavigationPolicy.canResume(menu, export, leaving, destroyed), false);
        export = false; menu = true; // SAF result restores menu, remains paused
        expect(NavigationPolicy.canResume(menu, export, leaving, destroyed), false);
        menu = false;
        expect(NavigationPolicy.canResume(menu, export, leaving, destroyed), true);
        leaving = true; // confirm return, subsequent onResume must not resume
        expect(NavigationPolicy.canResume(menu, export, leaving, destroyed), false);
        destroyed = true;
        expect(NavigationPolicy.canResume(menu, export, leaving, destroyed), false);
        expect(NavigationPolicy.canPlay(1, false, true), false); // old game alive
        expect(NavigationPolicy.canPlay(2, false, true), false); // observation unavailable
        expect(NavigationPolicy.canPlay(0, false, true), true);  // observed absent
        expect(NavigationPolicy.canPlay(0, true, true), false);  // import/check busy
        expect(NavigationPolicy.canPlay(0, false, false), false);
        expect(NavigationPolicy.gameAbsent(1), false);
        expect(NavigationPolicy.gameAbsent(2), false);
        expect(NavigationPolicy.gameAbsent(0), true);
        System.out.println("NavigationPolicy focused modeled transitions passed: " + checks);
    }
}
