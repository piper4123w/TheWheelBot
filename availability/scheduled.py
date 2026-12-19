from datetime import time
from zoneinfo import ZoneInfo

from vote.voting import Vote
from availability.scheduled_trigger import ScheduledTrigger

# ============================================================

# Configuration

# ============================================================

CHANNEL_ID = 1352333984067092644  # TODO: manually set to general for now, probably should come from the json OR the wheel data channel

# Central Time - automatically handles CST/CDT

CENTRAL = ZoneInfo("America/Chicago")

HH_Day_Selection_TitleKey = "HH Day Selection"

# ============================================================

# Scheduled Jobs

# ============================================================

async def send_day_selection_vote(bot):
    """
    Creates a HH Day Selection vote every Friday night
    at 9:00 PM Central Time.
    """

    await bot.wait_until_ready()

    channel = bot.get_channel(CHANNEL_ID)

    if channel is None:
        print(
            f"[{HH_Day_Selection_TitleKey}-StartVote] "
            f"Could not find channel {CHANNEL_ID}"
        )
        return

    print(
        f"[{HH_Day_Selection_TitleKey}-StartVote] "
        "Scheduler started."
    )

    while not bot.is_closed():

        trigger = ScheduledTrigger(
            day=4,  # Friday
            time=time(hour=21),
            timezone=CENTRAL
        )

        # Pause until the next Friday at 9:00 PM.
        await trigger.async_awaitTrigger()

        try:
            vote = Vote(
                bot=bot,
                channel_id=CHANNEL_ID,
                title_key=HH_Day_Selection_TitleKey,
                options=[
                    "Monday",
                    "Tuesday",
                    "Wednesday",
                    "Thursday",
                    "Friday",
                    "Saturday"
                ]
            )

            await vote.create()

            print(
                f"[{HH_Day_Selection_TitleKey}-StartVote] "
                "Vote created successfully."
            )

        except Exception as e:
            print(
                f"[{HH_Day_Selection_TitleKey}-StartVote] "
                f"Failed to create vote: {e}"
            )

async def count_day_selection_vote_task(bot):
    """
    Counts the HH Day Selection vote every Sunday at 9:00 PM
    Central Time.

    The vote is located by searching Discord message history
    rather than relying on in-memory state.
    """

    await bot.wait_until_ready()

    channel = bot.get_channel(CHANNEL_ID)

    if channel is None:
        print(
            f"[{HH_Day_Selection_TitleKey}-EndVote] "
            f"Could not find channel {CHANNEL_ID}"
        )
        return

    print(
        f"[{HH_Day_Selection_TitleKey}-EndVote] "
        "Scheduler started."
    )

    while not bot.is_closed():

        trigger = ScheduledTrigger(
            day=6,  # Sunday
            time=time(hour=21, minute=0),
            timezone=CENTRAL
        )

        # Pause until the next Sunday at 9:00 PM.
        await trigger.async_awaitTrigger()

        try:
            # Reconstruct the vote configuration.
            #
            # No reference to the original Vote object is required.
            vote = Vote(
                bot=bot,
                channel_id=CHANNEL_ID,
                title_key=HH_Day_Selection_TitleKey,
                options=[
                    "Monday",
                    "Tuesday",
                    "Wednesday",
                    "Thursday",
                    "Friday"
                ]
            )

            # Find, count, and complete the vote.
            winners = await vote.complete(
                HH_Day_Selection_TitleKey
            )

            await channel.send(
                f"📊 **{HH_Day_Selection_TitleKey} - Vote Results**\n\n"
                f"{Vote.generate_winner_text(winners)}"
            )

            print(
                f"[{HH_Day_Selection_TitleKey}-EndVote] "
                f"Vote completed. Winners: {winners}"
            )

        except Exception as e:
            print(
                f"[{HH_Day_Selection_TitleKey}-EndVote] "
                f"Failed to count vote: {e}"
            )

# ============================================================

# Scheduler Startup

# ============================================================

# Tracks whether the scheduled jobs have already been started.
#
# discord.py dispatches on_ready on every gateway connection,
# including reconnects after a dropped connection. Without this
# guard, every reconnect would spawn a fresh set of scheduler
# tasks, and each task would post its own vote every Friday,
# causing the number of votes to grow over time.
_jobs_started = False


def start_scheduled_jobs(bot):
    """
    Starts all recurring scheduled jobs.

    This function is idempotent: no matter how many times it is
    called (e.g. on_ready firing on every reconnect), the jobs
    are only started once per process.
    """

    global _jobs_started

    if _jobs_started:
        return

    _jobs_started = True

    bot.loop.create_task(
        send_day_selection_vote(bot)
    )

    bot.loop.create_task(
        count_day_selection_vote_task(bot)
    )

    print(
        "[Scheduler] Scheduled jobs started."
    )