import pandas as pd
import numpy as np
import psycopg2
import psycopg2.extras
import os
from datetime import datetime

def get_db():
    return psycopg2.connect(
        host=os.environ.get('DB_HOST', 'localhost'),
        database=os.environ.get('DB_NAME', 'taskflow'),
        user=os.environ.get('DB_USER', 'postgres'),
        password=os.environ.get('DB_PASSWORD', 'postgres'),
        port=os.environ.get('DB_PORT', 5432)
    )

def get_analytics(user_id: int) -> dict:
    """
    Fetch all tasks for a user and compute analytics using Pandas & NumPy.
    Returns a dict ready to be serialised as JSON.
    """
    conn = get_db()
    cur  = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(
        'SELECT id, title, priority, status, created_at FROM tasks WHERE user_id = %s',
        (user_id,)
    )
    rows = cur.fetchall()
    cur.close(); conn.close()

    # ── Empty state ────────────────────────────────────────────────────────────
    if not rows:
        return {
            'total': 0,
            'completed': 0,
            'pending': 0,
            'in_progress': 0,
            'completion_pct': 0.0,
            'priority_breakdown': {'high': 0, 'medium': 0, 'low': 0},
            'status_breakdown':   {'completed': 0, 'pending': 0, 'in_progress': 0},
            'avg_tasks_per_day': 0.0,
            'most_active_day': None,
            'completion_trend': [],
        }

    # ── Build DataFrame ────────────────────────────────────────────────────────
    df = pd.DataFrame(rows)
    df['created_at'] = pd.to_datetime(df['created_at'])
    df['date']       = df['created_at'].dt.date

    # ── Core counts (NumPy) ────────────────────────────────────────────────────
    total       = int(len(df))
    statuses    = df['status'].values                         # numpy array
    completed   = int(np.sum(statuses == 'completed'))
    pending     = int(np.sum(statuses == 'pending'))
    in_progress = int(np.sum(statuses == 'in_progress'))

    completion_pct = round(float(completed / total * 100), 1) if total else 0.0

    # ── Priority breakdown ─────────────────────────────────────────────────────
    priority_counts = df['priority'].value_counts().to_dict()
    priority_breakdown = {
        'high':   int(priority_counts.get('high', 0)),
        'medium': int(priority_counts.get('medium', 0)),
        'low':    int(priority_counts.get('low', 0)),
    }

    # ── Status breakdown ───────────────────────────────────────────────────────
    status_counts = df['status'].value_counts().to_dict()
    status_breakdown = {
        'completed':   int(status_counts.get('completed', 0)),
        'pending':     int(status_counts.get('pending', 0)),
        'in_progress': int(status_counts.get('in_progress', 0)),
    }

    # ── Daily activity ─────────────────────────────────────────────────────────
    daily = df.groupby('date').size()
    avg_tasks_per_day = round(float(np.mean(daily.values)), 2)
    most_active_day   = str(daily.idxmax()) if len(daily) else None

    # ── Completion trend (last 7 days with data) ───────────────────────────────
    trend_df = (
        df[df['status'] == 'completed']
        .groupby('date')
        .size()
        .reset_index(name='count')
        .sort_values('date')
        .tail(7)
    )
    completion_trend = [
        {'date': str(r['date']), 'count': int(r['count'])}
        for _, r in trend_df.iterrows()
    ]

    return {
        'total':             total,
        'completed':         completed,
        'pending':           pending,
        'in_progress':       in_progress,
        'completion_pct':    completion_pct,
        'priority_breakdown': priority_breakdown,
        'status_breakdown':   status_breakdown,
        'avg_tasks_per_day':  avg_tasks_per_day,
        'most_active_day':    most_active_day,
        'completion_trend':   completion_trend,
    }
