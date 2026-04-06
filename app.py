import dash
from dash import dcc, html, Input, Output, State, clientside_callback
import dash_bootstrap_components as dbc
from database import get_spatial_aggregations, get_temporal_aggregations, fetch_unique_values
from visualizations import get_spatial_map, get_spline_area_chart
import pandas as pd
from datetime import datetime

app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])

# Fetching unique types live from the 8 Million Row endpoint directly
AVAILABLE_CRIMES_CACHE = fetch_unique_values('primary_type')

def get_crime_types():
    if not AVAILABLE_CRIMES_CACHE:
        return [{'label': 'THEFT', 'value': 'THEFT'}, {'label': 'BATTERY', 'value': 'BATTERY'}]
    return [{'label': str(t), 'value': str(t)} for t in AVAILABLE_CRIMES_CACHE]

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

TIME_BLOCKS = [
    {'label': 'Midnight (12am-5am)', 'value': 'Midnight'},
    {'label': 'Morning (5am-12pm)', 'value': 'Morning'},
    {'label': 'Afternoon (12pm-5pm)', 'value': 'Afternoon'},
    {'label': 'Evening (5pm-9pm)', 'value': 'Evening'},
    {'label': 'Night (9pm-12am)', 'value': 'Night'}
]

app.layout = html.Div(id='main-wrapper', style={'backgroundColor': '#F8F9FA'}, children=[
    dbc.Container([
        dbc.Row([
            dbc.Col(html.H2("Chicago Crime Analysis Dashboard", className="py-4 fw-bold", style={"color": "#9B59B6"}), width=12),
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

                        html.Label("Year (Max 4 for Performance):", className="fw-bold text-dark bg-transparent"),
                        dcc.Dropdown(
                            id='filter-year', 
                            options=get_year_options(), 
                            value=[2001, 2010, 2020, 2025],  # Explicit default years requested
                            multi=True, 
                            placeholder="Select up to 4 Years", 
                            className="mb-3 text-dark"
                        ),
                        
                        html.Label("Crime Type:", className="fw-bold text-dark bg-transparent"),
                        dcc.Dropdown(id='filter-crime', options=get_crime_types(), multi=True, placeholder="All Crime Types", className="mb-3 text-dark"),
                        
                        html.Label("Month:", className="fw-bold text-dark bg-transparent"),
                        dcc.Dropdown(id='filter-month', options=MONTH_OPTIONS, multi=True, placeholder="All Months", className="mb-3 text-dark"),
                        
                        html.Label("Day of Week:", className="fw-bold text-dark bg-transparent"),
                        dcc.Dropdown(id='filter-dow', options=DOW_OPTIONS, multi=True, placeholder="All Days", className="mb-3 text-dark"),
                        
                        html.Label("Time of Day:", className="fw-bold mt-2 text-dark bg-transparent"),
                        dbc.Checklist(
                            id='filter-time', 
                            options=TIME_BLOCKS, 
                            value=[],
                            inline=True,
                            className="mb-4 mt-2",
                            label_style={"marginRight": "15px", "cursor": "pointer", "padding": "4px 8px", "background": "#E9ECEF", "borderRadius": "4px"},
                        )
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
                ], className="mb-4 shadow-sm")
                
            ], width=9)
        ])
    ], fluid=True, className="min-vh-100 py-2")
])


@app.callback(
    Output('filter-year', 'value'),
    Input('filter-year', 'value')
)
def restrict_year_count(years):
    # Enforces visual limit to prevent more than 4 trace comparisons at a time to keep UI fast
    if years and len(years) > 4:
        return years[-4:]
    return dash.no_update


@app.callback(
    Output('temporal-spline', 'figure'),
    Output('spatial-map', 'figure'),
    Input('filter-year', 'value'),
    Input('filter-month', 'value'),
    Input('filter-dow', 'value'),
    Input('filter-time', 'value'),
    Input('filter-crime', 'value'),
    Input('spatial-agg', 'value'),
    Input('spatial-map', 'relayoutData')
)
def update_visuals(years, months, dows, time_range, crimes, spatial_agg_mode, relayout_data):
        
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

    # Extreme Performance: Execute queries directly against Chicago Open Data Portal Backend!
    spatial_df = get_spatial_aggregations(spatial_agg, years=years, months=months, dows=dows, time_blocks=time_range, crimes=crimes)
    temporal_df = get_temporal_aggregations(years=years, months=months, dows=dows, time_blocks=time_range, crimes=crimes)

    return get_spline_area_chart(temporal_df, dark_mode=False), get_spatial_map(spatial_df, dark_mode=False, spatial_agg=spatial_agg, zoom=zoom, center=center)


if __name__ == '__main__':
    app.run(debug=True, port=8050)
