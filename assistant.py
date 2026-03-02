from llm_client import query_llm
from state_encoder import encode_game_state


def get_player_advice(game):
    state = encode_game_state(game)

    prompt = f"""
You are a tactical assistant for a turn-based strategy game.

Game state:
{state}

Give ONE short actionable tip for the current player.
"""

    try:
        reply = query_llm(prompt)

        if not reply:
            return "AI Assistant: No clear advantage detected."

        # ---- ADD THIS BLOCK ----
        MAX_CHARS = 20000
        advice = reply.strip()
        if len(advice) > MAX_CHARS:
            advice = advice[:MAX_CHARS] + "..."
        # ------------------------

        return advice

    except Exception as e:
        return f"AI error: {e}"
