import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from sklearn.preprocessing import MinMaxScaler

st.set_page_config(
    page_title="Atlantic Recording – Spain Top 50 Lifecycle Dashboard",
    page_icon="🎵",
    layout="wide"
)

@st.cache_data
def load_data():
    import os
    def pick(name):
        return name if os.path.exists(name) else f"data/{name}"

    chart = pd.read_csv(pick("spain_top50_clean.csv"), parse_dates=["date"])
    lifecycle = pd.read_csv(
        pick("song_lifecycle_with_timing.csv"),
        parse_dates=["entry_date", "exit_date", "peak_date", "popularity_peak_date"]
    )
    daily_churn = pd.read_csv(pick("daily_churn.csv"), parse_dates=["date"])
    monthly_churn = pd.read_csv(pick("monthly_churn.csv"))

    chart["is_explicit"] = chart["is_explicit"].astype(bool)
    lifecycle["is_explicit"] = lifecycle["is_explicit"].astype(bool)
    lifecycle["content_type"] = lifecycle["is_explicit"].map({True: "Explicit", False: "Clean"})

    return chart, lifecycle, daily_churn, monthly_churn

chart, lifecycle, daily_churn, monthly_churn = load_data()

STAGE_ORDER = ["New Entry", "Growth", "Peak", "Mature", "Decline"]
STAGE_COLORS = {"New Entry": "#84A9FF", "Growth": "#38BDF8", "Peak": "#22C55E", "Mature": "#F59E0B", "Decline": "#EF4444"}
CONTENT_COLORS = {"Clean": "#38BDF8", "Explicit": "#EF4444"}
ALBUM_COLORS = {"single": "#22C55E", "album": "#F59E0B"}

# ── Sidebar ───────────────────────────────────────────────────
st.sidebar.title("🎵 Filters")
min_date = lifecycle["entry_date"].min().date()
max_date = chart["date"].max().date()
date_range = st.sidebar.date_input("Entry Date Range", [min_date, max_date], min_value=min_date, max_value=max_date)

stages       = st.sidebar.multiselect("Lifecycle Stage", STAGE_ORDER, default=STAGE_ORDER)
album_types  = st.sidebar.multiselect("Album Type", sorted(lifecycle["album_type"].unique()), default=sorted(lifecycle["album_type"].unique()))
content_type = st.sidebar.multiselect("Content Type", ["Clean", "Explicit"], default=["Clean", "Explicit"])

td_min, td_max = int(lifecycle["total_days"].min()), int(lifecycle["total_days"].max())
days_range = st.sidebar.slider("Total Days on Playlist Range", td_min, td_max, (td_min, td_max))

# ── Filter ────────────────────────────────────────────────────
mask = (
    (lifecycle["entry_date"].dt.date >= date_range[0]) &
    (lifecycle["entry_date"].dt.date <= (date_range[1] if len(date_range) > 1 else date_range[0])) &
    (lifecycle["lifecycle_stage"].isin(stages)) &
    (lifecycle["album_type"].isin(album_types)) &
    (lifecycle["content_type"].isin(content_type)) &
    (lifecycle["total_days"] >= days_range[0]) &
    (lifecycle["total_days"] <= days_range[1])
)
flifecycle = lifecycle[mask].copy()
fchart = chart[chart["song_id"].isin(flifecycle["song_id"])].copy()

# ── Header ────────────────────────────────────────────────────
st.title("🎵 Atlantic Recording Corporation")
st.subheader("Spain Top 50 — Content Maturity & Playlist Rotation Dashboard")
st.markdown("---")

if flifecycle.empty:
    st.warning("No data matches your filters.")
    st.stop()

# ── KPI Cards ─────────────────────────────────────────────────
finished = flifecycle[~flifecycle["is_currently_active"]]

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total Songs",         f"{len(flifecycle):,}")
k2.metric("Avg Days on Playlist",f"{finished['total_days'].mean():.1f}" if len(finished) else "—")
k3.metric("Avg Entry-to-Peak",   f"{flifecycle['time_to_peak_days'].mean():.1f} days")
k4.metric("Avg Daily Churn Rate",f"{daily_churn[daily_churn['date'].dt.date.between(date_range[0], date_range[-1])]['churn_rate'].mean()*100:.1f}%")
k5.metric("Re-Entry Rate",       f"{(flifecycle['n_runs'] > 1).mean()*100:.1f}%")
st.markdown("---")

tab1, tab2, tab3, tab4 = st.tabs([
    "📊 Lifecycle Overview",
    "🔄 Stage & Rotation Analytics",
    "🏷️ Content Maturity Comparison",
    "🔍 Song Drill-Down"
])

# ── TAB 1 ─────────────────────────────────────────────────────
with tab1:
    st.header("Lifecycle Overview")

    artist_agg = flifecycle.groupby("artist").agg(
        Total_Songs      = ("song_id", "count"),
        Avg_Days         = ("total_days", "mean"),
        Avg_Peak_Position= ("peak_position", "mean")
    ).reset_index()
    artist_agg = artist_agg[artist_agg["Total_Songs"] >= 2]
    artist_agg["Avg_Days"] = artist_agg["Avg_Days"].round(1)
    artist_agg["Avg_Peak_Position"] = artist_agg["Avg_Peak_Position"].round(1)

    if not artist_agg.empty:
        scaler = MinMaxScaler()
        artist_agg["Longevity_Score"] = scaler.fit_transform(artist_agg[["Avg_Days"]]).round(3)
        artist_agg = artist_agg.sort_values("Avg_Days", ascending=False)

        col1, col2 = st.columns(2)
        with col1:
            st.subheader("🟢 Top 10 Longest-Retained Artists")
            top10 = artist_agg.head(10)
            fig = px.bar(top10, x="Avg_Days", y="artist", orientation="h",
                         color="Avg_Days", color_continuous_scale="Greens",
                         text="Avg_Days")
            fig.update_layout(yaxis=dict(autorange="reversed"), coloraxis_showscale=False, height=400)
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            st.subheader("🔴 Bottom 10 Fastest-Churning Artists")
            bot10 = artist_agg.tail(10).sort_values("Avg_Days")
            fig = px.bar(bot10, x="Avg_Days", y="artist", orientation="h",
                         color="Avg_Days", color_continuous_scale="Reds_r",
                         text="Avg_Days")
            fig.update_layout(coloraxis_showscale=False, height=400)
            st.plotly_chart(fig, use_container_width=True)

        st.subheader("📋 Full Artist Retention Leaderboard (2+ songs in filter)")
        st.dataframe(
            artist_agg.sort_values("Longevity_Score", ascending=False).reset_index(drop=True),
            use_container_width=True, height=400
        )
    else:
        st.info("No artist has 2+ songs in the current filter — widen the filters to see the leaderboard.")

    st.subheader("📈 Total Days on Playlist — Distribution")
    fig = px.histogram(flifecycle, x="total_days", nbins=30, color_discrete_sequence=["steelblue"])
    fig.add_vline(x=flifecycle["total_days"].mean(),   line_dash="dash", line_color="red",    annotation_text="Mean")
    fig.add_vline(x=flifecycle["total_days"].median(), line_dash="dash", line_color="orange", annotation_text="Median")
    st.plotly_chart(fig, use_container_width=True)

# ── TAB 2 ─────────────────────────────────────────────────────
with tab2:
    st.header("Lifecycle Stage & Playlist Rotation")

    stage_agg = flifecycle.groupby("lifecycle_stage").agg(
        Song_Count = ("song_id", "count"),
        Avg_Days   = ("total_days", "mean")
    ).reset_index()
    stage_agg["Avg_Days"] = stage_agg["Avg_Days"].round(1)

    c1, c2 = st.columns(2)
    with c1:
        ordered = stage_agg.sort_values("Song_Count", ascending=False)
        fig = go.Figure(go.Bar(
            x=ordered["lifecycle_stage"], y=ordered["Song_Count"], text=ordered["Song_Count"],
            marker_color=[STAGE_COLORS.get(s, "#999999") for s in ordered["lifecycle_stage"]],
            textposition="outside",
        ))
        fig.update_layout(title="Songs by Lifecycle Stage", xaxis_title="Lifecycle Stage", yaxis_title="Song Count")
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        ordered2 = stage_agg.sort_values("Avg_Days", ascending=False)
        fig = go.Figure(go.Bar(
            x=ordered2["lifecycle_stage"], y=ordered2["Avg_Days"], text=ordered2["Avg_Days"],
            marker_color=[STAGE_COLORS.get(s, "#999999") for s in ordered2["lifecycle_stage"]],
            textposition="outside",
        ))
        fig.update_layout(title="Avg Days on Playlist by Stage", xaxis_title="Lifecycle Stage", yaxis_title="Avg Total Days")
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("📦 Peak Position by Lifecycle Stage")
    fig = go.Figure()
    for s in [s for s in STAGE_ORDER if s in flifecycle["lifecycle_stage"].unique()]:
        sub = flifecycle[flifecycle["lifecycle_stage"] == s]
        fig.add_trace(go.Box(y=sub["peak_position"], name=s, marker_color=STAGE_COLORS.get(s, "#999999")))
    fig.update_yaxes(autorange="reversed", title="Peak Chart Position")
    fig.update_layout(title="Peak Position Distribution per Stage", xaxis_title="Lifecycle Stage", showlegend=False)
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("🔄 Daily Entry / Exit Flow & Churn Rate")
    dchurn = daily_churn[daily_churn["date"].dt.date.between(date_range[0], date_range[-1])]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=dchurn["date"], y=dchurn["entries"], name="Entries", marker_color="#1DB954"))
    fig.add_trace(go.Bar(x=dchurn["date"], y=-dchurn["exits"], name="Exits", marker_color="#E63946"))
    fig.update_layout(barmode="relative", height=380, title="Daily Entries (+) vs Exits (−)", yaxis_title="Song Count")
    st.plotly_chart(fig, use_container_width=True)

    fig2 = px.line(dchurn, x="date", y="churn_rate", title="Daily Churn Rate")
    fig2.update_yaxes(tickformat=".0%")
    st.plotly_chart(fig2, use_container_width=True)

    st.subheader("🗓️ Monthly Rotation Regime")
    REGIME_COLORS = {"Stable": "#457B9D", "Volatile": "#E63946"}
    fig3 = go.Figure(go.Bar(
        x=monthly_churn["month"], y=monthly_churn["avg_churn_rate"],
        marker_color=[REGIME_COLORS.get(r, "#999999") for r in monthly_churn["rotation_regime"]],
    ))
    fig3.update_layout(title="Monthly Avg Churn Rate — Stable vs Volatile", xaxis_title="Month", yaxis_title="Avg Churn Rate")
    fig3.update_yaxes(tickformat=".0%")
    st.plotly_chart(fig3, use_container_width=True)

# ── TAB 3 ─────────────────────────────────────────────────────
with tab3:
    st.header("Content Maturity Comparison")

    content_agg = flifecycle.groupby("content_type").agg(
        Total_Songs = ("song_id", "count"),
        Avg_Days    = ("total_days", "mean"),
        Avg_Peak    = ("peak_position", "mean"),
        Decline_Rate= ("lifecycle_stage", lambda s: (s == "Decline").mean())
    ).reset_index()
    content_agg["Avg_Days"] = content_agg["Avg_Days"].round(1)
    content_agg["Avg_Peak"] = content_agg["Avg_Peak"].round(1)
    content_agg["Decline_Rate"] = (content_agg["Decline_Rate"] * 100).round(1)

    album_agg = flifecycle.groupby("album_type").agg(
        Total_Songs = ("song_id", "count"),
        Avg_Days    = ("total_days", "mean"),
        Avg_Peak    = ("peak_position", "mean"),
        Decline_Rate= ("lifecycle_stage", lambda s: (s == "Decline").mean())
    ).reset_index()
    album_agg["Avg_Days"] = album_agg["Avg_Days"].round(1)
    album_agg["Avg_Peak"] = album_agg["Avg_Peak"].round(1)
    album_agg["Decline_Rate"] = (album_agg["Decline_Rate"] * 100).round(1)

    c1, c2 = st.columns(2)
    with c1:
        fig = go.Figure(go.Bar(
            x=content_agg["content_type"], y=content_agg["Avg_Days"], text=content_agg["Avg_Days"],
            marker_color=[CONTENT_COLORS.get(c, "#999999") for c in content_agg["content_type"]],
            textposition="outside",
        ))
        fig.update_layout(title="Avg Days on Playlist: Explicit vs Clean", xaxis_title="", yaxis_title="Avg Days on Playlist")
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        fig = go.Figure(go.Bar(
            x=album_agg["album_type"], y=album_agg["Avg_Days"], text=album_agg["Avg_Days"],
            marker_color=[ALBUM_COLORS.get(a, "#999999") for a in album_agg["album_type"]],
            textposition="outside",
        ))
        fig.update_layout(title="Avg Days on Playlist: Single vs Album", xaxis_title="", yaxis_title="Avg Days on Playlist")
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("📦 Total Days Box Plot by Album Type")
    fig = go.Figure()
    for a in [a for a in sorted(album_types) if a in flifecycle["album_type"].unique()]:
        sub = flifecycle[flifecycle["album_type"] == a]
        fig.add_trace(go.Box(y=sub["total_days"], name=a, marker_color=ALBUM_COLORS.get(a, "#999999")))
    fig.update_layout(title="Retention Distribution per Album Type", xaxis_title="Album Type", yaxis_title="Total Days", showlegend=False)
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("🌡️ Stage × Album Type Heatmap (Avg Days)")
    pivot = flifecycle.pivot_table(index="lifecycle_stage", columns="album_type",
                                    values="total_days", aggfunc="mean").round(1)
    pivot = pivot.reindex([s for s in STAGE_ORDER if s in pivot.index])
    fig = px.imshow(pivot, text_auto=True, color_continuous_scale="RdYlGn",
                     title="Average Days on Playlist — Stage vs Album Type")
    fig.update_layout(height=400)
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("⏱️ Duration vs Retention Trade-off")
    fig = go.Figure()
    for a in [a for a in sorted(album_types) if a in flifecycle["album_type"].unique()]:
        sub = flifecycle[flifecycle["album_type"] == a]
        fig.add_trace(go.Scatter(
            x=sub["duration_ms"], y=sub["total_days"], mode="markers", name=a,
            marker=dict(
                size=sub["total_tracks"], sizemode="area",
                sizeref=2. * flifecycle["total_tracks"].max() / (40. ** 2),
                sizemin=4, color=ALBUM_COLORS.get(a, "#999999"),
            ),
            text=sub["song"] + " — " + sub["artist"],
            hovertemplate="%{text}<br>Duration: %{x} ms<br>Total Days: %{y}<extra></extra>",
        ))
    fig.update_layout(title="Song Duration vs Days on Playlist", xaxis_title="Duration (ms)", yaxis_title="Total Days on Playlist")
    st.plotly_chart(fig, use_container_width=True)

# ── TAB 4 ─────────────────────────────────────────────────────
with tab4:
    st.header("Song Drill-Down")
    col1, col2 = st.columns(2)
    with col1:
        selected_artist = st.selectbox("Select Artist", sorted(flifecycle["artist"].unique()))
    artist_songs = flifecycle[flifecycle["artist"] == selected_artist]
    with col2:
        selected_song = st.selectbox("Select Song", sorted(artist_songs["song"].unique()))

    song_row = artist_songs[artist_songs["song"] == selected_song].iloc[0]

    if song_row is None:
        st.warning("No data for this combination.")
    else:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Entry Date", song_row["entry_date"].date().isoformat())
        m2.metric("Exit Date", "Still Active" if song_row["is_currently_active"] else song_row["exit_date"].date().isoformat())
        m3.metric("Peak Position", int(song_row["peak_position"]))
        m4.metric("Total Days", int(song_row["total_days"]))

        st.subheader(f"📅 Daily Chart Position — {selected_song}")
        strace = fchart[fchart["song_id"] == song_row["song_id"]].sort_values("date")
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=strace["date"], y=strace["position"], mode="lines+markers", line=dict(width=3)))
        fig.update_yaxes(autorange="reversed", title="Chart Position")
        fig.update_layout(height=420, title=f"{selected_song} — Position Over Time", hovermode="x unified")
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("📋 Daily Chart Rows")
        table_df = strace[["date", "position", "popularity", "album_type", "is_explicit"]].reset_index(drop=True)
        table_df["date"] = table_df["date"].dt.date
        st.dataframe(table_df, use_container_width=True)

        st.subheader(f"🎤 Other Songs by {selected_artist} in Current Filter")
        others = artist_songs[["song", "total_days", "peak_position", "lifecycle_stage"]].sort_values("total_days", ascending=False)
        fig = go.Figure(go.Bar(
            x=others["song"], y=others["total_days"], text=others["total_days"],
            marker_color=[STAGE_COLORS.get(s, "#999999") for s in others["lifecycle_stage"]],
            textposition="outside",
        ))
        fig.update_layout(title=f"Days on Playlist — {selected_artist} Catalog", xaxis_title="", yaxis_title="Total Days")
        st.plotly_chart(fig, use_container_width=True)

st.markdown("---")
st.caption("Atlantic Recording Corporation — Spain Top 50 Lifecycle Dashboard | Built with Streamlit & Plotly")