from automaton_commons.utils.locks.LockCore import LockCore, LockDef


# ==============================================
# Lock system
# ==============================================
class Lock(LockCore):
    DAILIES = "Dailies"
    ASSIGNMENTS = "Assignments"
    ECHO_OF_WAR = "EchoOfWar"

    DEFINITIONS = [
        LockDef(DAILIES),
        LockDef(ASSIGNMENTS),
        LockDef(ECHO_OF_WAR, LockDef.WEEKLY),
    ]
