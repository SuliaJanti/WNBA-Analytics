

import base64
from dotenv import load_dotenv 
import json
import os
import requests
import time
import webcolors
import logging 

import streamlit as st
import folium
from streamlit_folium import st_folium


from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderServiceError

import numpy as np
import pandas as pd
from pathlib import Path
import matplotlib

import plotly.graph_objects as go

st.set_page_config(
    page_title="WNBA Player Analytics Dashboard",
    page_icon="🏀",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# custom CSS
st.markdown("""
<style>
.hover-link {
    color: #1E90FF;  /* Initial color - dodger blue */
    text-decoration: none;
    transition: color 0.3s ease;
}
.hover-link:hover {
    color: #FF4500;  /* Hover color - orange red */
    text-decoration: underline;
}
[data-testid="stVerticalBlock"] > [style*="flex-direction: column;"] > [data-testid="stVerticalBlock"] {
    background-color: #2C3E50;
    padding: 20px;
    border-radius: 10px;
    margin: 10px 0;
}

[data-testid="stVerticalBlock"] > [style*="flex-direction: column;"] > [data-testid="stVerticalBlock"]:nth-of-type(2n) {
    background-color: #34495E;
}

.main-content {
    display: flex;
    justify-content: space-between;
}
body {
    background: linear-gradient(120deg, #2c3e50 0%, #3498db 100%);
    color: white;
    font-family: 'Helvetica Neue', Arial, sans-serif;
}

.main-content {
    margin-bottom: 50px;
}
h1, h2, h3 {
    color: #ecf0f1;
    text-shadow: 2px 2px 4px rgba(0,0,0,0.5);
}
.stDataFrame {
    background-color: rgba(255, 255, 255, 0.1);
    border-radius: 10px;
    padding: 10px;
}
.stats-section {
    background-color: rgba(192, 57, 43, 0.7);
}
.player-comparison-section {
    background-color: rgba(220, 20, 60, 0.2);
    border-radius: 10px;
    padding: 20px;
    margin-bottom: 20px;
}
.chatbot-section {
    background-color: rgba(255, 69, 0, 0.1);
    border-radius: 10px;
    padding: 20px;
    margin-bottom: 20px;
}
.filtered-data-section {
    background-color: #4C51BF;
    border-radius: 10px;
    padding: 20px;
    margin-top: 20px;
    border: 2px solid #60A5FA;
    box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
}
""", unsafe_allow_html=True)

#Image display function

def encode_image(img_path):
    return base64.b64encode(Path(img_path).read_bytes()).decode()

#display image

st.markdown(
    f"""
    <div style="display: flex; flex-direction: column; align-items: center; text-align: center;">
        <img src='data:image/png;base64,{encode_image('wnba-logo.png')}' class='img-fluid' style="max-width: 200px; margin-bottom: 20px;">
        <h1 style="margin-bottom: 5px; font-size: 3em;">WNBA Player Analytics Dashboard</h1>
        <p style="max-width: 800px; margin-bottom: 20px; font-size: 1.2em; line-height: 1.6;">
            Explore comprehensive WNBA player statistics with this interactive dashboard.
            <br>Data Source: <a href="https://www.basketball-reference.com/" target="_blank" class="hover-link">Basketball-reference.com</a>
        </p>
        <p style="color: #F42C38; font-size: 0.9em; margin-bottom: 20px;">
            This dashboard was made using <a href="https://github.com/elizabethsiegle/wnba-analytics-dash-ai-insights/blob/main/app.py">elisabethsiegle</a> on github Project as a guide
            <br>DISCLAIMER: Its originally intended to have a chatbot, however I hate chatbots so I didnt put it in here
        </p>
    </div>
    """,
    unsafe_allow_html=True
)

#sidebar controls
st.sidebar.header("Filter Options")
st.html(
    """
<style>
[data-testid="stSidebarContent"] {
background-color:#48494B;
}
"""
)

selected_season = st.sidebar.selectbox('Season', list(reversed(range(1997, 2027))))

#data loading function
@st.cache_data
def fetch_player_data(season):
    url = f"https://www.basketball-reference.com/wnba/years/{season}_per_game.html"
    dataframes = pd.read_html(url, header=0)
    df = dataframes[0]
    df = df[df.G != 'G'].fillna(0)  # Remove repeated header rows and fill NaNs
    df = df.drop(['G'], axis=1)  # Drop the 'G' column as it's not needed

    #convert percentage to float
    percentage_cols = ['FG%', '3P%', '2P%', 'eFG%', 'FT%']
    for col in percentage_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col].astype(str).str.replace('%','',regex=False).astype(float), errors='coerce') / 100

    #convert numeric to float
    numeric_columns = ['Age', 'GS', 'MP', 'FG', 'FGA', '3P', '3PA', '2P', '2PA', 'FT', 'FTA', 'ORB', 'DRB', 'TRB', 'AST', 'STL', 'BLK', 'TOV', 'PF', 'PTS']
    for col in numeric_columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

    #make sure player and team columns are strings
    df['Player'] = df['Player'].astype(str)
    df['Team'] = df['Team'].astype(str)

    #Handle any remaining problematic columns and turn them into strings
    for col in df.columns:
        if df[col].dtype == object:
            df[col] = df[col].astype(str)

    return df

#usage

player_data = fetch_player_data(selected_season)
    
#colorize the multiselct options
def colorize_multiselect_options(teams: list[str], team_colors: dict[str,str]) -> None:
    rules = ""

    for i, team in enumerate(teams):
        color = team_colors.get(team, "#FFFFFF") #default white if team color not found
        rules += f"""
    .stMultiSelect div[data-baseweb="select] span[data-baseweb="tag"]:nth-child({i+1}){{
        background-color: {color}
        color:white
    }}
    """
    #apply css rules to page
    st.markdown(f"<style>{rules}</style>", unsafe_allow_html=True)


#create team list
teams = sorted([team for team in player_data.Team.unique()])

#define colors
team_colors = {
    'NYL': '#6ECEB2',    # Green for NY Liberty
    'ATL': '#C8102E',
    'CON': '#FC4C02',
    'DAL': '#C4D600',
    'IND': '#041E42',
    'LVA': '#010101',
    'MIN': '#236192',
    'SEA': '#2C5234',  # Blue for Seattle Storm
    'PHO': '#CB6015',  # Orange for Phoenix Mercury
    'LAS': '#702F8A',  # Purple for LA Sparks
    'CHI': '#418FDE',  # Light Blue for Chicago Sky
    'WAS': '#C8102E'
}

#get full name from abreviations
def get_team_abbr(teams):
    abbr_map = {
        'Atlanta Dream': 'ATL',
        'Chicago Sky': 'CHI',
        'Connecticut Sun': 'CON',
        'Dallas Wings': 'DAL',
        'Indiana Fever': 'IND',
        'Las Vegas Aces': 'LVA',
        'Los Angeles Sparks': 'LAS',
        'Minnesota Lynx': 'MIN',
        'New York Liberty': 'NYL',
        'Phoenix Mercury': 'PHO',
        'Seattle Storm': 'SEA',
        'Washington Mystics': 'WAS'
    }
    return abbr_map.get(teams, '')

selected_teams = st.sidebar.multiselect('Team',teams,teams)
#colorize_multiselect_options(teams, team_colors) #DOESNT WORK FOR NOW

positions = ['C', 'F', 'G', 'F-G', 'C-F']
selected_positions = st.sidebar.multiselect('Position', positions,positions)

player_data = player_data[~((player_data['Player'] == 'Celeste Taylor') & (player_data['Team'] == 'Connecticut Sun'))]

#Filter players by team and position selected then sort by point
filtered_data = player_data[
    (player_data.Team.isin(selected_teams)) &
    (player_data.Pos.isin(selected_positions))
].sort_values(by='PTS', ascending=False)

#find the closest color to from the webcolor library to the rgb color

def closest_color(rgb):
    colors = {
        'red': (255, 0, 0), 'blue': (0, 0, 255), 'green': (0, 128, 0),
        'purple': (128, 0, 128), 'orange': (255, 165, 0),
        'pink': (255, 192, 203), 'black': (0, 0, 0), 'white': (255, 255, 255),
        'gray': (128, 128, 128), 'lightblue': (173, 216, 230), 'lightgreen': (144, 238, 144),
        'lightred': (255, 102, 102), 'beige': (245, 245, 220), 'darkblue': (0, 0, 139),
        'darkgreen': (0, 100, 0), 'darkpurple': (48, 25, 52), 'cadetblue': (95, 158, 160),
        'darkred': (139, 0, 0), 'lightgray': (211, 211, 211)
    }
    return min(colors, key=lambda color: sum((a-b)**2 for a, b in zip(colors[color], rgb)))

fallback_coordinates = {
    'Atlanta Dream': (33.7490, -84.3880),
    'Chicago Sky': (41.8781, -87.6298),
    'Connecticut Sun': (41.4901, -72.0992),
    'Dallas Wings': (32.7355, -97.1080),
    'Indiana Fever': (39.7684, -86.1581),
    'Las Vegas Aces': (36.1699, -115.1398),
    'Los Angeles Sparks': (34.0522, -118.2437),
    'Minnesota Lynx': (44.9778, -93.2650),
    'New York Liberty': (40.6782, -73.9442),
    'Phoenix Mercury': (33.4484, -112.0740),
    'Seattle Storm': (47.6062, -122.3321),
    'Washington Mystics': (38.9072, -77.0369)
}

def geocode_with_retry(geolocator, city, max_retries=3):
    for _ in range(max_retries):
        try:
            return geolocator.geocode(city)
        except (GeocoderTimedOut, GeocoderServiceError):
            time.sleep(1)
    return None



#creating the map
@st.cache_data
def create_map():
    teams_locations = {
        'Atlanta Dream': ('Atlanta, GA', 'https://dream.wnba.com/'),
        'Chicago Sky': ('Chicago, IL', 'https://sky.wnba.com/'),
        'Connecticut Sun': ('Uncasville, CT', 'https://sun.wnba.com/'),
        'Dallas Wings': ('Arlington, TX', 'https://wings.wnba.com/'),
        'Indiana Fever': ('Indianapolis, IN', 'https://fever.wnba.com/'),
        'Las Vegas Aces': ('Las Vegas, NV', 'https://aces.wnba.com/'),
        'Los Angeles Sparks': ('Los Angeles, CA', 'https://sparks.wnba.com/'),
        'Minnesota Lynx': ('Minneapolis, MN', 'https://lynx.wnba.com/'),
        'New York Liberty': ('Brooklyn, NY', 'https://liberty.wnba.com/'),
        'Phoenix Mercury': ('Phoenix, AZ', 'https://mercury.wnba.com/'),
        'Seattle Storm': ('Seattle, WA', 'https://storm.wnba.com/'),
        'Washington Mystics': ('Washington, D.C.', 'https://mystics.wnba.com/')
    }

    m = folium.Map(location=[39.8283,-98.5795], zoom_start=4) #center the map in the US

    #turning it into coodinates
    geolocator = Nominatim(user_agent="wnba_app")

    for team, (city,url) in teams_locations.items():
        try:
            location = geocode_with_retry(geolocator, city)
            if location is None:
                #use fallback coodinates if the geocoding fails
                lat, lon = fallback_coordinates[team]
            else:
                lat, lon = location.latitude, location.longitude
            
            #color lookup
            abbr = get_team_abbr(team)
            hex_color = team_colors.get(abbr,'#000000')
            rgb = webcolors.hex_to_rgb(hex_color)
            folium_color = closest_color(rgb)

            #create popup HTML with the team info and link
            popup_html = f"""
            <b>{team}</b><br>
            {city}<br>
            <a href="{url}" target="_blank">Visit Team Website</a>
            """

            folium.Marker(
                location=[lat,lon],
                popup = folium.Popup(popup_html, max_width=300),
                tooltip = team,
                icon=folium.Icon(color=folium_color)
            ).add_to(m)

        except Exception as e:
            st.warning(f"Couldnt add marker for {team}: {str(e)}")

    return m

# Initialize session state for selected player
if 'selected_player' not in st.session_state:
    st.session_state.selected_player = None
# Near the top of your app, after initializing session state
if 'top_players' not in st.session_state:
    st.session_state.top_players = None
if 'stat_column' not in st.session_state:
    st.session_state.stat_column = None

def update_selected_player(player):
    st.session_state.selected_player = player


def clean_percentage(value):
    if isinstance(value,str):
        return pd.to_numeric(value.rtrip('%'), errors='coerce') / 100
    elif pd.isna(value):
        return np.nan
    else:
        return float(value)
    
player_data['FG%']= player_data['FG%'].apply(clean_percentage)

stat_options = {
    "Points": "PTS",
    "Assists": "AST",
    "Rebounds": "TRB",
    "Steals": "STL",
    "Blocks": "BLK",
    "Field Goal %": "FG%",
    "3-Point %": "3P%"
}

#map
st.subheader("WNBA Team Locations")
st_folium(create_map(),width=500,height=500)
col1, col2 = st.columns(2)
col3 = st.container()
            
with col1:
    #chart
    st.markdown('<div class="chart-section">', unsafe_allow_html=True)
    st.subheader("Player Stats")

    #dropdown for stat selection
    selected_stat = st.selectbox("Select Stat", list(stat_options.keys()))
    stat_column = stat_options[selected_stat]

    st.subheader(f"Top Players ({selected_stat})")
    chart_type = st.radio("Select chat type:", ("Pie Chart", "Bar Chart"))

    filtered_data[stat_column] = pd.to_numeric(filtered_data[stat_column],errors='coerce')

    #slider
    max_stat_value = filtered_data[stat_column].max()
    if filtered_data[stat_column].dropna().empty or pd.isna(max_stat_value):
        max_stat_value = 0

    if max_stat_value >0:
        min_stat_value = st.slider(f"Minimum {selected_stat}", min_value=0.0, max_value=float(max_stat_value), value=0.0, step=0.1)
    else:
        st.warning(f"No valid data found for {selected_stat}. Slider disabled.")
        min_stat_value = 0.0
    
    #filter based on the slider value
    filtered_data = filtered_data[filtered_data[stat_column] >= min_stat_value]

    top_players = filtered_data.nlargest(5, stat_column)
    st.session_state.top_players = filtered_data.nlargest(10,stat_column)
    st.session_state.stat_column = stat_column

    hover_text = [f"{player}<br>Team: {team}<br>Position: {pos}<br>{selected_stat}: {value:.2f}" 
                  for player, team, pos, value in zip(top_players['Player'], top_players['Team'], top_players['Pos'], top_players[stat_column])]

    colors = [team_colors.get(team, '#000000') for team in top_players['Team']]

    #create charts
    if chart_type == "Bar Chart":
        fig = go.Figure(data=[go.Bar(
            x= top_players['Player'],
            y= top_players[stat_column],
            marker_color= colors,
            text= top_players[stat_column],
            textposition= 'auto',
        )])

        fig.update_layout(
            title=f"Top 5 Players - {selected_stat}",
            xaxis_title = "Player",
            yaxis_title = selected_stat,
        )

    else:
        fig = go.Figure(data=[go.Pie(
            labels=top_players['Player'],
            values=top_players[stat_column],
            marker=dict(colors=colors),  # Use team colors for pie slices
            textposition='inside',
            textinfo='label+percent',
            insidetextorientation='radial',
            hole=0.3,
        )])
        fig.update_traces(textfont_size=12)
        fig.update_layout(
            title=f"Top 5 Players - {selected_stat} Distribution",
            showlegend=False,
        )
    
    fig.update_layout(
        height = 400,
        margin = dict(l=0,r=0,t=40,b=0),
        font=dict(color='white'),
    )

    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.markdown('<div class="stats-section">', unsafe_allow_html=True)
    st.subheader("Quick Stats")
    if not top_players.empty:
        st.metric(f"Average {selected_stat}", f"{top_players[stat_column].mean():.2f}")
        highest_player = top_players.loc[top_players[stat_column].idxmax()]
        st.metric(f"Highest {selected_stat}", f"{highest_player['Player']} ({highest_player[stat_column]:.2f})")
        st.metric("Players Shown", f"{len(top_players)}")
    else:
        st.warning("No players match the current filter.")

    def color_team(val):
        color = team_colors.get(val, 'black')  # Default to black if team not found
        return f'color: {color}; font-weight: bold;'
    
    styled_df = top_players[["Player", stat_column, "Team"]].style\
        .set_properties(**{'background-color':'#f0f0f0'})\
        .map(color_team, subset=['Player','Team'])\
        .map(lambda x: 'color: black; font-weight: bold;', subset=[stat_column])\
        .format({stat_column:'{:.2f}'})

    st.write(styled_df)
    st.markdown('<div>', unsafe_allow_html=True)

with col3:
    #display filtered data
    st.markdown('<div class="filtered-data-section>', unsafe_allow_html=True)
    st.subheader("Filtered Player Data", text_alignment='center')
    st.markdown(f"** Dataset: {filtered_data.shape[0]} rows and {filtered_data.shape[1]} columns.**")

    numeric_columns = filtered_data.select_dtypes(include=['float64','int64']).columns
    formatter = {}

    for col in numeric_columns:
        if col == 'PTS':
            formatter[col] = '{:.0f}'.format
        else:
            formatter[col] = '{:.2f}'.format

    styled_data = (filtered_data.style
        .format(formatter)
        .background_gradient(cmap='coolwarm', subset=['PTS', 'AST', 'TRB'])
        .set_properties(**{'text-align': 'center'})
        .set_table_styles([dict(selector='th', props=[('text-align', 'center')])])
        )
    
    st.dataframe(styled_data, height=400)

    def get_csv_download_link(df):
        csv = df.to_csv(index=False)
        b64 = base64.b64encode(csv.encode()).decode()
        return f'<a href="data:file/csv;base64,{b64}" download="wnba_stats.csv">Download CSV</a>'
    
    st.markdown(get_csv_download_link(filtered_data), unsafe_allow_html=True)

col1 = st.columns(1)[0]
with col1:
    st.subheader("Player Comparison", text_alignment='center')

    #select players to compare
    players = player_data['Player'].unique()

    def safe_index(name, default=0):
        return players.index(name) if name in players else default
    
    selected_players = st.multiselect("Select 2 players", players, key='selected_players', max_selections=2)

    def normalize(value, min_value, max_value):
        try:
            value = float(value)
            return 100 * (value - min_value) / (max_value - min_value) if max_value > min_value else 50
        except (ValueError, TypeError):
            return 0
        
    if len(selected_players) >=2:
        stats_to_compare = ['PTS', 'AST', 'TRB', 'STL', 'BLK', 'FG%', '3P%', 'FT%']

        for stat in stats_to_compare:
            player_data[stat] = pd.to_numeric(player_data[stat], errors = 'coerce')

        stat_minmax = {
            stat: (player_data[stat].min(), player_data[stat].max())
            for stat in stats_to_compare
        }

        normalized_stats = {}

        for stat in stats_to_compare:
            min_val = player_data[stat].min()
            max_val = player_data[stat].max()

            normalized_stats[stat] = [
            normalize(player_data[player_data['Player'] == selected_players[0]].iloc[0][stat], min_val, max_val),
            normalize(player_data[player_data['Player'] == selected_players[1]].iloc[0][stat], min_val, max_val)]

        #create radar chart only if 2 players selected

        fig = go.Figure()

        #player1
        fig.add_trace(go.Scatterpolar(
            r = [normalized_stats[stat][0] for stat in stats_to_compare],
            theta = stats_to_compare,
            fill = 'toself',
            name = selected_players[0],
        ))

        #player2
        fig.add_trace(go.Scatterpolar(
            r = [normalized_stats[stat][1] for stat in stats_to_compare],
            theta = stats_to_compare,
            fill = 'toself',
            name = selected_players[1],
        ))

        fig.update_layout(
            polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
            showlegend=True,
            legend=dict(
                font=dict(size=16),  # Increase font size
                itemsizing='constant',  # Make legend items a constant size
                itemwidth=30,  # Adjust item width
                yanchor="top",  # Anchor to the top
                y=0.99,  # Position at the top
                xanchor="right",  # Anchor to the right
                x=0.99,  # Position at the left
                bgcolor="rgba(255, 255, 255, 0.5)",  # Semi-transparent background
                bordercolor="Black",  # Border color
                borderwidth=2,  # Border width
            ),
            title=dict(
                text=f"{selected_players[0]} vs {selected_players[1]} Comparison",
                font=dict(size=24)  # Increase title font size
            ),
            width=700,  # Adjust as needed
            height=700  # Adjust as needed
        )
        left_col, middle_col, right_col = st.columns([1, 3, 1])

        with middle_col:
                st.plotly_chart(fig, use_container_width=True)

        comparison_df = pd.DataFrame({
                'Stat': stats_to_compare,
                selected_players[0]: [
                    player_data.loc[player_data['Player'] == selected_players[0], stat].iloc[0]
                    for stat in stats_to_compare
                ],
                selected_players[1]: [
                    player_data.loc[player_data['Player'] == selected_players[1], stat].iloc[0]
                    for stat in stats_to_compare
                ],
            })
        st.table(comparison_df, hide_index= None)
    

    


st.markdown(
    """
    <style>
        .footer {
            position: fixed;
            left: 0;
            bottom: 0;
            width: 100%;
            background-color: rgba(0,0,0,0.7);
            color: white;
            text-align: center;
            padding: 10px;
            font-size: 14px;
        }
    </style>

    <div class="footer">
        <a href="https://github.com/SuliaJanti/WNBA-analytics.git" 
           target="_blank" 
           style="color:#1E90FF; text-decoration:none;">
           Code here on GitHub
        </a>
    </div>
    """,
    unsafe_allow_html=True)