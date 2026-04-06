import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

def get_spatial_map(agg_df, dark_mode=True, spatial_agg='block', zoom=9.5, center=None):
    if agg_df.empty:
        fig = go.Figure()
        fig.update_layout(
            title='No Data for Selected Filters',
            template='plotly_dark' if dark_mode else 'plotly_white',
            margin={"r":0,"t":40,"l":0,"b":0}
        )
        return fig
    
    if 'total_crimes' in agg_df.columns:
        agg_df['plot_size'] = agg_df['total_crimes'].clip(upper=agg_df['total_crimes'].quantile(0.95))
    else:
        agg_df['plot_size'] = []
    
    num_crimes = agg_df['primary_type'].nunique() if not agg_df.empty else 0
    if num_crimes <= 10:
        color_seq = px.colors.qualitative.Bold
    else:
        color_seq = px.colors.qualitative.Alphabet
        
    max_bubble = 18 if spatial_agg == 'block' else (25 if spatial_agg == 'beat' else 40)
    
    fig = px.scatter_mapbox(agg_df, lat="avg_lat", lon="avg_lon", hover_name=spatial_agg,
                            hover_data={'primary_type': True, 'total_crimes': True, 'plot_size': False, 'avg_lat': False, 'avg_lon': False},
                            color="primary_type", size="plot_size",
                            color_discrete_sequence=color_seq,
                            opacity=0.8, size_max=max_bubble,
                            title=f'Spatial Hotspots (Aggregated by {spatial_agg.capitalize().replace("_", " ")}, Top Crime Highlighted)',
                            template='plotly_dark' if dark_mode else 'plotly_white')
                            
    fig.update_layout(mapbox_style="carto-darkmatter" if dark_mode else "carto-positron")
    
    if center and 'lat' in center and 'lon' in center:
        fig.update_layout(mapbox=dict(center=dict(lat=center['lat'], lon=center['lon']), zoom=zoom))
    else:
        fig.update_layout(mapbox=dict(center=dict(lat=41.8781, lon=-87.6298), zoom=zoom))
        
    fig.update_layout(margin={"r":0,"t":40,"l":0,"b":0},
                      legend=dict(yanchor="top", y=0.99, xanchor="left", x=0.01, 
                                  bgcolor="rgba(0,0,0,0.5)" if dark_mode else "rgba(255,255,255,0.7)"))
    return fig


def get_spline_area_chart(agg_df, time_range=None, dark_mode=True):
    if agg_df.empty:
        fig = go.Figure()
        fig.update_layout(
            title='No Data for Selected Filters',
            template='plotly_dark' if dark_mode else 'plotly_white',
            margin={"r":10,"t":40,"l":10,"b":10}
        )
        return fig
        
    agg_df['year'] = agg_df['year'].astype(str)
    
    all_bins = list(range(24))
    active_years = agg_df['year'].unique()
    idx = pd.MultiIndex.from_product([active_years, all_bins], names=['year', 'hour'])
    agg = agg_df.set_index(['year', 'hour']).reindex(idx).fillna(0).reset_index()
        
    agg['time_bin_str'] = agg['hour'].apply(lambda x: f"{int(x):02d}:00")
    
    fig = px.line(
        agg, 
        x='time_bin_str', 
        y='count',
        color='year',
        title='Crime Volume Distribution Throughout the Day (Year-Over-Year)',
        template='plotly_dark' if dark_mode else 'plotly_white',
        line_shape='spline',
        color_discrete_sequence=px.colors.qualitative.Pastel
    )
    
    fig.update_traces(fill='tozeroy', line=dict(width=3))
    
    gridcolor = '#333333' if dark_mode else '#E5E5E5'
    
    fig.update_layout(
        xaxis_title="Time of Day (1 hour intervals)",
        yaxis_title="Volume",
        margin={"r":10,"t":40,"l":10,"b":10},
        xaxis=dict(showgrid=False),
        yaxis=dict(showgrid=True, gridcolor=gridcolor),
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)'
    )
    return fig
