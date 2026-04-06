import dash
from dash import dcc, html, Input, Output, State, clientside_callback
import dash_bootstrap_components as dbc
from database import get_connection, check_and_load_years, get_spatial_aggregations, get_temporal_aggregations
from visualizations import get_spatial_map, get_spline_area_chart
from predictive_model import get_predictions
from prescriptive_analytics import generate_recommendations
from data_pipeline import start_background_job
import pandas as pd
from datetime import datetime

start_background_job()

app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])

def get_beat_options():
    try:
        conn = get_connection()
        df = conn.execute("SELECT DISTINCT beat FROM crimes WHERE beat IS NOT NULL").df()
        conn.close()
        beats = sorted([str(b) for b in df['beat'].tolist() if b])
        return [{'label': f"Beat {b}", 'value': b} for b in beats]
    except Exception:
        return [{'label': "Beat 1424", 'value': "1424"}]

def get_crime_types():
    try:
        conn = get_connection()
        df = conn.execute("SELECT DISTINCT primary_type FROM crimes WHERE primary_type IS NOT NULL").df()
        conn.close()
        types = sorted([str(t) for t in df['primary_type'].tolist() if t])
        return [{'label': t, 'value': t} for t in types]
    except Exception:
        return []

def get_year_options():
    try:
        current_year = datetime.now().year
        return [{'label': str(y), 'value': y} for y in range(2001, current_year + 1)]
    except Exception:
        return [{'label': '2024', 'value': 2024}]

MONTH_OPTIONS = [{'label': datetime(2000, m, 1).strftime('%B'), 'value': m} for m in range(1, 13)]
DOW_OPTIONS = [
    {'label': 'Monday', 'value': 0},
    {'label': 'Tuesday', 'value': 1},
    {'label': 'Wednesday', 'value': 2},
    {'label': 'Thursday', 'value': 3},
    {'label': 'Friday', 'value': 4},
    {'label': 'Saturday', 'value': 5},
    {'label': 'Sunday', 'value': 6}
]

slider_marks = {i: f"{i}:00" for i in range(0, 24, 4)}

app.layout = html.Div(id='main-wrapper', children=[
    dbc.Container([
        dbc.Row([
            dbc.Col(html.H2("Chicago Crime Analysis Dashboard", className="py-4 fw-bold", style={"color": "#9B59B6"}), width=10),
            dbc.Col(dbc.Switch(id='theme-toggle', label='Dark Mode', value=True, className="mt-4"), width=2)
        ]),
        html.Hr(className="mt-0 mb-4"),
        
        dbc.Row([
            # SIDEBAR PANE
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader("Global Filters & Inputs", className="fw-bold"),
                    dbc.CardBody([
                        html.H6("Visual Filters:", className="text-info mt-2 mb-2"),
                        
                        html.Label("Spatial Aggregation:", className="fw-bold mt-2 text-dark bg-transparent"),
                        dbc.RadioItems(
                            id='spatial-agg',
                            options=[
                                {'label': ' Auto (Zoom)', 'value': 'auto'},
                                {'label': ' Comm. Area', 'value': 'community_area'},
                                {'label': ' Beat', 'value': 'beat'},
                                {'label': ' Block', 'value': 'block'}
                            ],
                            value='auto',
                            inline=False,
                            className="mb-3",
                            style={'color': 'inherit'}
                        ),

                        html.Label("Year:", className="fw-bold text-dark bg-transparent"),
                        # We use dcc.Loading specifically targeting this component so users know a download could occur
                        dcc.Dropdown(id='filter-year', options=get_year_options(), multi=True, placeholder="All Years", className="mb-3 text-dark"),
                        
                        html.Label("Crime Type:", className="fw-bold text-dark bg-transparent"),
                        dcc.Dropdown(id='filter-crime', options=get_crime_types(), multi=True, placeholder="All Crime Types", className="mb-3 text-dark"),
                        
                        html.Label("Month:", className="fw-bold text-dark bg-transparent"),
                        dcc.Dropdown(id='filter-month', options=MONTH_OPTIONS, multi=True, placeholder="All Months", className="mb-3 text-dark"),
                        
                        html.Label("Day of Week:", className="fw-bold text-dark bg-transparent"),
                        dcc.Dropdown(id='filter-dow', options=DOW_OPTIONS, multi=True, placeholder="All Days", className="mb-3 text-dark"),
                        
                        html.Label("Time Range (1 Hour intervals):", className="fw-bold mt-2 text-dark bg-transparent"),
                        dcc.RangeSlider(
                            id='filter-time', min=0, max=23, step=1, value=[0, 23],
                            marks=slider_marks,
                            className="mb-4 mt-2"
                        ),
                        
                        html.Hr(className="my-4"),
                        
                        html.H6("Predictive Model Inputs:", className="text-info mb-3"),
                        html.Label("Target Beat:", className="fw-bold text-dark bg-transparent"),
                        dcc.Dropdown(id='pred-beat', options=get_beat_options(), value="1424", className="mb-3 text-dark"),
                        
                        html.Label("Target Hour:", className="fw-bold mt-2 text-dark bg-transparent"),
                        dcc.Slider(
                            id='pred-hour', min=0, max=23, step=1, value=12, 
                            marks={i: str(i) for i in range(0, 24, 4)}, 
                            className="mb-4 mt-2"
                        ),
                        
                        html.Button("Generate Prescriptions", id='btn-predict', className="btn btn-info w-100 fw-bold")
                    ])
                ], className="shadow-sm h-100")
            ], width=3, className="mb-4"),
            
            # MAIN CONTENT PANE
            dbc.Col([
                # 1. Map at the top
                dbc.Card([
                    dbc.CardBody(dcc.Loading(dcc.Graph(id='spatial-map', style={"height": "450px"})))
                ], className="mb-4 shadow-sm"),
                
                # 2. Spline Area Chart below Map
                dbc.Card([
                    dbc.CardBody(dcc.Loading(dcc.Graph(id='temporal-spline', style={"height": "350px"})))
                ], className="mb-4 shadow-sm"),
                
                # 3. Prescriptive Output at the bottom
                dbc.Card([
                    dbc.CardHeader("🔮 AI Prescriptive Output", className="fw-bold"),
                    dbc.CardBody(dcc.Loading(html.Div(id='output-prediction', className="p-2")))
                ], className="mb-5 shadow-sm")
                
            ], width=9)
        ])
    ], fluid=True, className="min-vh-100 py-2")
])


clientside_callback(
    """
    function(dark_mode) {
        document.documentElement.setAttribute('data-bs-theme', dark_mode ? 'dark' : 'light');
        if(dark_mode) {
             document.getElementById('main-wrapper').style.backgroundColor = '#121212';
        } else {
             document.getElementById('main-wrapper').style.backgroundColor = '#F8F9FA';
        }
        
        var list = document.getElementsByTagName("LABEL");
        for (var i = 0; i < list.length; i++) {
            if(list[i].className && list[i].className.includes("text-dark")) {
                 if(dark_mode){
                     list[i].style.color = "#FFFFFF";
                 } else {
                     list[i].style.color = "#000000";
                 }
            }
        }
        return window.dash_clientside.no_update;
    }
    """,
    Output("theme-toggle", "id"), 
    Input("theme-toggle", "value"),
)

@app.callback(
    Output('temporal-spline', 'figure'),
    Output('spatial-map', 'figure'),
    Input('filter-year', 'value'),
    Input('filter-month', 'value'),
    Input('filter-dow', 'value'),
    Input('filter-time', 'value'),
    Input('filter-crime', 'value'),
    Input('theme-toggle', 'value'),
    Input('spatial-agg', 'value'),
    Input('spatial-map', 'relayoutData')
)
def update_visuals(years, months, dows, time_range, crimes, is_dark_mode, spatial_agg_mode, relayout_data):
    # Smart Data Loader - Will ping Socrata API explicitly for 5s-10s if year is missing
    check_and_load_years(years)
        
    zoom = 9.5
    center = None
    if relayout_data:
        if 'mapbox.zoom' in relayout_data:
            zoom = relayout_data['mapbox.zoom']
        if 'mapbox.center' in relayout_data:
            center = relayout_data['mapbox.center']
            
    if spatial_agg_mode == 'auto':
        if zoom < 10:
            spatial_agg = 'community_area'
        elif zoom < 12:
            spatial_agg = 'beat'
        else:
            spatial_agg = 'block'
    else:
        spatial_agg = spatial_agg_mode

    # Extreme Performance: Pushdown millions of records seamlessly into DuckDB query!
    spatial_df = get_spatial_aggregations(spatial_agg, years=years, months=months, dows=dows, time_range=time_range, crimes=crimes)
    temporal_df = get_temporal_aggregations(years=years, months=months, dows=dows, time_range=time_range, crimes=crimes)

    return get_spline_area_chart(temporal_df, time_range, is_dark_mode), get_spatial_map(spatial_df, is_dark_mode, spatial_agg, zoom, center)


@app.callback(
    Output('output-prediction', 'children'),
    Input('btn-predict', 'n_clicks'),
    State('filter-month', 'value'),
    State('filter-dow', 'value'),
    State('pred-beat', 'value'),
    State('pred-hour', 'value')
)
def update_prescriptive(n, month_list, dow_list, beat, hour):
    if n is None:
        return html.Div("Configure parameters on the left and click generate to see AI-driven recommendations.")
        
    now = datetime.now()
    month = month_list[0] if month_list else now.month
    dow = dow_list[0] if dow_list else now.weekday()
    
    try:
        conn = get_connection()
        df_latlon = conn.execute(f"SELECT AVG(latitude) as lat, AVG(longitude) as lon FROM crimes WHERE strpos(beat, '{beat}') > 0").df()
        conn.close()
        
        lat = df_latlon['lat'].iloc[0] if not df_latlon.empty and not pd.isna(df_latlon['lat'].iloc[0]) else 41.8781
        lon = df_latlon['lon'].iloc[0] if not df_latlon.empty and not pd.isna(df_latlon['lon'].iloc[0]) else -87.6298
    except Exception:
        lat, lon = 41.8781, -87.6298

    vol_pred, probs = get_predictions(now.year, int(month), now.day, int(hour), int(dow), float(lat), float(lon), str(beat))
    
    if vol_pred is None:
        return html.Div("Error: Model files not found. Please train first.", className="text-danger")
        
    recs = generate_recommendations(beat, vol_pred, probs)
    
    items = [html.Li(r, className="mb-2") for r in recs]
    return html.Ul(items, className="list-unstyled mb-0", style={"fontSize": "1.1rem"})


if __name__ == '__main__':
    app.run(debug=True, port=8050)
