package jp.nabu.srw3;

/** Pure gate predicates shared by Activity callbacks and focused host checks. */
final class NavigationPolicy {
    static boolean canResume(boolean menuOpen, boolean exportPending, boolean leaving, boolean destroyed) {
        return !menuOpen && !exportPending && !leaving && !destroyed;
    }
    static boolean gameAbsent(int observedState) { return observedState == 0; }
    static boolean canPlay(int observedState, boolean busy, boolean inputReady) {
        return gameAbsent(observedState) && !busy && inputReady;
    }
}
