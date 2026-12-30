from fmvcore.exits import Exit


class TestTheExitCodes:
    def test_each_outcome_has_the_code_a_script_reads(self):
        # Arrange
        outcomes = list(Exit)

        # Act
        codes = {outcome.name: int(outcome) for outcome in outcomes}

        # Assert
        assert codes == {
            "DONE": 0,
            "BAD_REQUEST": 2,
            "DOES_NOT_FIT": 3,
            "LIMIT_BROKEN": 4,
            "TOOL_FAILED": 5,
        }
