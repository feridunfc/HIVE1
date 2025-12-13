from core.utils.logger import get_logger

logger = get_logger("Skill.DiagramGenerator")


class DiagramGenerator:
    async def generate_sequence_diagram(self, context: str) -> str:
        logger.info("Generating sequenceDiagram diagram")
        return """
        sequenceDiagram
            participant User
            participant Script
            participant Logger

            User->>Script: Run Command
            Script->>Logger: Log Info
            Script->>Subprocess: Execute ls -la
            Subprocess-->>Script: Return Output
            Script-->>User: Show Result
        """