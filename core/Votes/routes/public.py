from flask import render_template
from core.Votes import bp
from core.Votes.models import Votes

SYNCED_SERVERS = ["Cherry", "Spirit", "Lotus", "Tulip"]
PINATA_GOAL = 400


@bp.route('/')
def Index():
    raw_vote_counts = Votes.query.filter(Votes.ServerName.in_(SYNCED_SERVERS)).all()

    amounts = [row.Amount for row in raw_vote_counts if row.Amount is not None]
    timestamps = []
    for row in raw_vote_counts:
        if row.LastUpdated:
            try:
                timestamps.append(int(row.LastUpdated))
            except (TypeError, ValueError):
                pass

    synced_votes = max(amounts) if amounts else 0
    last_updated = max(timestamps) if timestamps else 0

    return render_template(
        "Votes/index.html",
        syncedVotes=synced_votes,
        voteGoal=PINATA_GOAL,
        lastUpdated=last_updated,
        syncedServers=SYNCED_SERVERS,
    )
