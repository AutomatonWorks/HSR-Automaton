from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel


class SupportCharacter:

    @classmethod 
    def _Check(cls):
        Logger.Log("+=+=+ Check +=+=+", LogLevel.DEBUG)

    @classmethod
    def ClaimRewards(cls):
        Logger.Log(" ---> ClaimRewards SupportCharacter Start", LogLevel.DEBUG)
        # TODO Macro
