# NETFLIX DATA ANALYSIS DASHBOARD

import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# PAGE CONFIGURATION

st.set_page_config(
    page_title="Netflix Data Explorer",
    layout="wide"
)

# LOAD CLEANED DATASET

DATA_PATH = Path("data/netflix_titles_cleaned.csv")

if not DATA_PATH.exists():
    st.error(
        "Cleaned dataset not found. "
        "Please place netflix_titles_cleaned.csv "
        "inside the data folder."
    )
    st.stop()

df = pd.read_csv(DATA_PATH)

# Convert date_added to datetime
df["date_added"] = pd.to_datetime(
    df["date_added"],
    errors="coerce"
)

# Ensure release_year is numeric
df["release_year"] = pd.to_numeric(
    df["release_year"],
    errors="coerce"
)

# Create duration variables if they aren't already present
if "duration_value" not in df.columns:
    df["duration_value"] = pd.to_numeric(
        df["duration"].str.extract(r"(\d+)")[0],
        errors="coerce"
    )

if "duration_unit" not in df.columns:
    df["duration_unit"] = (
        df["duration"]
        .str.extract(r"(min|Season|Seasons)", flags=0)[0]
        .str.lower()
    )

# Original dataset columns, excluding derived variables
original_columns = [
    "show_id", "type", "title", "director", "cast",
    "country", "date_added", "release_year",
    "rating", "duration", "listed_in", "description"
]

# DASHBOARD HEADER

st.title("Netflix Data Explorer")

st.markdown("""
Explore Netflix movies and television shows through
interactive visualizations and data analysis.

This dashboard examines content distribution,
release trends, production countries, genres,
and data quality.
""")

st.divider()

# SIDEBAR FILTERS

st.sidebar.header("Dashboard Filters")

# Content type filter
content_options = sorted(df["type"].dropna().unique())

selected_types = st.sidebar.multiselect(
    "Content Type",
    content_options,
    default=content_options
)

# Release year filter
min_year = int(df["release_year"].min())
max_year = int(df["release_year"].max())

selected_years = st.sidebar.slider(
    "Release Year",
    min_year,
    max_year,
    (min_year, max_year)
)

# Country filter
country_values = (
    df["country"]
    .dropna()
    .str.split(", ")
    .explode()
)

country_options = sorted(country_values.unique())

selected_countries = st.sidebar.multiselect(
    "Production Country",
    country_options
)

# Genre filter
genre_values = (
    df["listed_in"]
    .dropna()
    .str.split(", ")
    .explode()
)

genre_options = sorted(genre_values.unique())

selected_genres = st.sidebar.multiselect(
    "Genre",
    genre_options
)

# Rating filter
rating_options = sorted(df["rating"].dropna().unique())

selected_ratings = st.sidebar.multiselect(
    "Content Rating",
    rating_options
)

# APPLY FILTERS

filtered_df = df.copy()

# Filter by content type
if selected_types:
    filtered_df = filtered_df[
        filtered_df["type"].isin(selected_types)
    ]
else:
    filtered_df = filtered_df.iloc[0:0]

# Filter by release year
filtered_df = filtered_df[
    filtered_df["release_year"].between(
        selected_years[0],
        selected_years[1]
    )
]

# Filter by country
if selected_countries:
    filtered_df = filtered_df[
        filtered_df["country"].apply(
            lambda x: (
                isinstance(x, str) and
                bool(
                    set(x.split(", ")) &
                    set(selected_countries)
                )
            )
        )
    ]

# Filter by genre
if selected_genres:
    filtered_df = filtered_df[
        filtered_df["listed_in"].apply(
            lambda x: (
                isinstance(x, str) and
                bool(
                    set(x.split(", ")) &
                    set(selected_genres)
                )
            )
        )
    ]

# Filter by content rating
if selected_ratings:
    filtered_df = filtered_df[
        filtered_df["rating"].isin(selected_ratings)
    ]

# KEY PERFORMANCE INDICATORS

st.header("Netflix Catalog Overview")

total_titles = len(filtered_df)

total_movies = (
    filtered_df["type"] == "Movie"
).sum()

total_shows = (
    filtered_df["type"] == "TV Show"
).sum()

average_release_year = (
    filtered_df["release_year"].median()
)

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total Titles",
    f"{total_titles:,}"
)

col2.metric(
    "Movies",
    f"{total_movies:,}"
)

col3.metric(
    "TV Shows",
    f"{total_shows:,}"
)

col4.metric(
    "Median Release Year",
    f"{average_release_year:.0f}"
    if pd.notna(average_release_year)
    else "N/A"
)

st.caption(
    f"Currently displaying {total_titles:,} titles "
    "based on your selected filters."
)

st.divider()

# CONTENT DISTRIBUTION

st.header("Content Distribution")

if not filtered_df.empty:

    content_counts = (
        filtered_df["type"]
        .value_counts()
        .reset_index()
    )

    content_counts.columns = ["Content Type", "Count"]

    fig = px.pie(
        content_counts,
        names="Content Type",
        values="Count",
        title="Movies vs. TV Shows",
        hole=0.4
    )

    st.plotly_chart(fig, use_container_width=True)

else:
    st.warning("No titles match the selected filters.")

st.divider()

# RELEASE YEAR ANALYSIS


st.header("Release Trends")

if not filtered_df.empty:

    release_counts = (
        filtered_df.groupby("release_year")
        .size()
        .reset_index(name="Number of Titles")
    )

    fig = px.line(
        release_counts,
        x="release_year",
        y="Number of Titles",
        markers=True,
        title="Netflix Titles by Release Year"
    )

    fig.update_layout(
        xaxis_title="Release Year",
        yaxis_title="Number of Titles"
    )

    st.plotly_chart(fig, use_container_width=True)

    # Netflix additions over time
    additions = filtered_df.dropna(
        subset=["date_added"]
    ).copy()

    additions["Year Added"] = (
        additions["date_added"].dt.year
    )

    additions_counts = (
        additions.groupby("Year Added")
        .size()
        .reset_index(name="Number of Titles")
    )

    fig = px.bar(
        additions_counts,
        x="Year Added",
        y="Number of Titles",
        title="Netflix Titles Added by Year"
    )

    st.plotly_chart(fig, use_container_width=True)

st.divider()

# COUNTRY ANALYSIS

st.header("Production Countries")

country_data = filtered_df.dropna(
    subset=["country"]
).copy()

country_data["country"] = (
    country_data["country"].str.split(", ")
)

country_data = country_data.explode("country")

top_countries = (
    country_data["country"]
    .value_counts()
    .head(10)
    .reset_index()
)

top_countries.columns = ["Country", "Number of Titles"]

fig = px.bar(
    top_countries.sort_values("Number of Titles"),
    x="Number of Titles",
    y="Country",
    orientation="h",
    title="Top 10 Production Countries"
)

st.plotly_chart(fig, use_container_width=True)

st.divider()

# GENRE ANALYSIS

st.header("Genre Analysis")

genre_data = filtered_df["listed_in"].dropna().str.split(", ").explode()

top_genres = (
    genre_data.value_counts()
    .head(10)
    .reset_index()
)

top_genres.columns = ["Genre", "Number of Titles"]

fig = px.bar(
    top_genres.sort_values("Number of Titles"),
    x="Number of Titles",
    y="Genre",
    orientation="h",
    title="Top 10 Netflix Genres"
)

st.plotly_chart(fig, use_container_width=True)

st.divider()

# CONTENT RATING ANALYSIS

st.header("Content Ratings")

rating_data = (
    filtered_df["rating"]
    .value_counts()
    .reset_index()
)

rating_data.columns = ["Rating", "Number of Titles"]

fig = px.bar(
    rating_data,
    x="Rating",
    y="Number of Titles",
    title="Distribution of Content Ratings"
)

st.plotly_chart(fig, use_container_width=True)

st.divider()

# DATA QUALITY ANALYSIS

st.header("Data Quality Analysis")

# Analyze the original dataset columns
audit_df = df[original_columns].copy()

original_rows = len(audit_df)

# Count rows with at least one missing value
rows_with_missing = (
    audit_df.isnull().any(axis=1).sum()
)

# Calculate complete-case rows
complete_rows = (
    audit_df.dropna().shape[0]
)

percentage_missing_rows = (
    rows_with_missing / original_rows * 100
    if original_rows > 0 else 0
)

col1, col2, col3 = st.columns(3)

col1.metric(
    "Original Dataset Rows",
    f"{original_rows:,}"
)

col2.metric(
    "Rows with Missing Data",
    f"{rows_with_missing:,}"
)

col3.metric(
    "Complete Rows",
    f"{complete_rows:,}"
)

st.markdown(
    f"""
    **Impact of removing incomplete records:**

    Removing every row with at least one missing value
    would eliminate **{percentage_missing_rows:.2f}%**
    of the original dataset.
    """
)

# Missing values by column
missing_data = (
    audit_df.isnull().sum()
    .reset_index()
)

missing_data.columns = ["Column", "Missing Values"]

missing_data = missing_data[
    missing_data["Missing Values"] > 0
]

fig = px.bar(
    missing_data.sort_values("Missing Values"),
    x="Missing Values",
    y="Column",
    orientation="h",
    title="Missing Values by Column"
)

st.plotly_chart(fig, use_container_width=True)

st.info(
    "For this project, missing values were retained "
    "rather than deleting entire records. This preserved "
    "the available information in the dataset."
)

st.divider()

# EXPLORE INDIVIDUAL TITLES

st.header("Explore Netflix Titles")

search_term = st.text_input(
    "Search for a movie or TV show"
)

display_columns = [
    "show_id",
    "title",
    "type",
    "release_year",
    "rating",
    "duration",
    "country",
    "listed_in"
]

search_df = filtered_df.copy()

if search_term:
    search_df = search_df[
        search_df["title"].str.contains(
            search_term,
            case=False,
            na=False
        )
    ]

st.dataframe(
    search_df[display_columns],
    use_container_width=True,
    hide_index=True
)

# DOWNLOAD FILTERED DATA

csv_data = filtered_df.to_csv(index=False).encode("utf-8")

st.download_button(
    label="Download Filtered Dataset",
    data=csv_data,
    file_name="netflix_filtered_data.csv",
    mime="text/csv"
)

# FOOTER

st.divider()

st.caption(
    "Netflix Data Analysis Project | "
    "Created by Devin Rowland using Python, Pandas, Plotly, and Streamlit"
)