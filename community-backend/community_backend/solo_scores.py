"""Community campaign leaderboards for the most recent 1000 scored games."""
from fastapi import Depends, Request
from sqlalchemy import select, text

from .models import SoloRun, User
from .progression import fingerprint
from .schemas import SoloLevel, SoloProgress, SoloScoreSubmission


async def standings(db, board):
    rows = (await db.execute(
        select(SoloRun.id, SoloRun.score, SoloRun.lower_is_better, User.nickname)
        .join(User, User.id == SoloRun.user_id)
        .where(SoloRun.board == board, User.disabled.is_(False))
        .order_by(SoloRun.id.desc()).limit(1000)
    )).all()
    return sorted(rows, key=lambda r: r.score, reverse=bool(rows and not rows[0].lower_is_better))


def top_ten(rows):
    return [[row.score, row.nickname] for row in rows[:10]]


def mount_solo_scores(app, sessions, current_user, rate_limit, APIError):
    @app.get('/v1/solo/boards/{board}')
    async def leaderboard(board: str):
        async with sessions() as db:
            rows = await standings(db, board)
            return {'total': len(rows), 'tops': top_ten(rows)}

    @app.post('/v1/solo/scores')
    async def submit(body: SoloScoreSubmission, request: Request, identity=Depends(current_user)):
        await rate_limit(request, 'solo-score', 60)
        board = fingerprint(body.model_dump(exclude={'request_id', 'score'}))
        lower = body.order == 'decreasing'
        async with sessions.begin() as db:
            user = await db.scalar(select(User).where(User.id == identity[0].id).with_for_update())
            saved = await db.scalar(select(SoloRun).where(
                SoloRun.user_id == user.id, SoloRun.request_id == str(body.request_id)))
            if saved is not None:
                if saved.board != board or saved.score != body.score:
                    raise APIError('idempotency_conflict', 409)
                return saved.result

            # Serialize submissions on the same board, including its first two runs.
            await db.execute(text('SELECT pg_advisory_xact_lock(:key)'),
                             {'key': int(board[:15], 16)})
            run = SoloRun(board=board, user_id=user.id, request_id=str(body.request_id),
                          score=body.score, lower_is_better=lower)
            db.add(run)
            await db.flush()
            rows = await standings(db, board)
            rank = next(i for i, row in enumerate(rows, 1) if row.score == body.score)
            total = len(rows)
            rating = 10.0 if total == 1 else 10.0 * (1.0 - (rank - 1) / (total - 1))

            # Commit the rating with the run even if the client leaves the score screen.
            progress = SoloProgress.model_validate(user.solo_progress or {})
            levels = progress.campaigns.setdefault(body.campaign, {})
            level = levels.setdefault(body.level, SoloLevel(lower_is_better=lower))
            if rating > level.rating:
                level.rating = rating
                user.solo_progress = progress.model_dump()
                user.solo_progress_revision += 1
            run.result = dict(rank=rank, total=total, rating=rating, tops=top_ten(rows),
                              link='/v1/solo/boards/' + board)
            return run.result
