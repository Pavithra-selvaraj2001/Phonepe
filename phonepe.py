import os
import json
import requests
import streamlit as st
import pandas as pd
import numpy as np
import pymysql as db
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px

db_connection = db.connect(
    user = 'Pavi',
    password = 'Pavi_2001!',
    host = 'localhost',
    database = 'phonepe',
    autocommit = True
)

panel = st.sidebar.radio("MENU", ['HOME', 'INSURANCE', 'TRANSACTION', 'USER'])

if panel=='HOME':
    st.markdown(""" 
  # 📊PHONEPE TRANSACTION INSIGHTS
   """)

if panel=='TRANSACTION':
    analysis_option = st.selectbox("Select Analysis Type",["Average Transaction in Year",
                            "Average Amount Transaction in Category",
                           "Quarterly/Monthly Average Transaction Analysis by State"])
    if "Average Transaction in Year" in analysis_option:
      st.write("**YEAR-WISE AVERAGE TRANSACTION**")
      query = """
        SELECT year, avg(amount) as total_amount
        FROM aggregate_transaction
        GROUP BY year
        """                                     
      df = pd.read_sql(query, db_connection)      
      st.line_chart(df.set_index("year"))

    if "Average Amount Transaction in Category" in analysis_option:
      st.write("**CATEGORY-WISE AVERAGE TRANSACTION**")
      query = """
            SELECT year, name, avg(amount) as total_amount
            FROM phonepe.aggregate_transaction
            GROUP BY name,year order by year;
            """
      df = pd.read_sql(query, db_connection)
      select_year = st.selectbox("Select Year",df["year"].unique())
      filtered_year = df[df['year']==select_year].copy()
      filtered_year['Total_Amount_Cr'] = filtered_year['total_amount'] / 10000000
      fig,ax = plt.subplots()
      ax.bar(filtered_year['name'],filtered_year['total_amount'])
      ax.set_xlabel("Transaction Category")
      ax.set_ylabel("Transaction Amount (in Crores)")
      ax.set_title(f'Average Transaction in {select_year}')
      plt.xticks(rotation = 45)
      st.pyplot(fig)
      #st.bar_chart(filtered_year.set_index("name")["total_amount"])
    if "Quarterly/Monthly Average Transaction Analysis by State" in analysis_option:
       st.write("**State-Wise Quarterly/Monthly Average Transaction Analysis**")
       query = """
       select month, state, avg(amount) as avg_amount from phonepe.aggregate_transaction 
       group by month, state;
       """
       df = pd.read_sql(query, db_connection)
       select_states = st.multiselect("Select State",df['state'].unique())
       filter_state = df[df['state'].isin(select_states)]
       filter_state = filter_state.sort_values(by='month')
       state_text = ", ".join(select_states).upper()
       fig = px.line(
          filter_state,
          x = 'month',
          y = 'avg_amount',
          color = 'state',
          title = f'Monthly Wise Average Transaction in {state_text.upper()}',
          markers = True
       )
       fig.update_layout(
          xaxis_title = "Monthly Wise Transaction",
          yaxis_title = "Average Transaction Amount"
       )
       st.plotly_chart(fig)

if panel == 'INSURANCE':
  tab1,tab2,tab3 = st.tabs(["Insurance Penetration and Growth Potential Analysis",
                            "Insurance Engagement Analysis",
                           "Insurance Conversion Rate by State (India)"], width="stretch") 
  with tab1:
    query = """
            select year, max(amount) as total_premium, state from phonepe.top_insurance
            group by year, state; 
            """
    df = pd.read_sql(query, db_connection)
    select_year = st.multiselect("Select Year", df['year'].unique())
    if select_year:
      filter_year = df[df['year'].isin(select_year)]
    else:
       filter_year = df
    pie_data = (
       filter_year.groupby('state')['total_premium'].sum().reset_index()
    ) 
    pie_data = pie_data.sort_values(by = 'total_premium', ascending=False)
    top5 = pie_data.head(5)
    fig = px.pie(
       top5,
       names = 'state',
       values = 'total_premium',
       title ="State Wise Insurance Growth"
    )
    fig.update_layout(legend_title="States")
    st.plotly_chart(fig, use_container_width=True)

  with tab3:
     query = """
             select state, year, month, avg(amount) as avg_amount, sum(count) as total_count
             from phonepe.map_insurance group by year, month, state;
             """
     df = pd.read_sql(query, db_connection)
     
     selected_month = st.selectbox("Select month",sorted(df['month'].unique()))
     selected_year = st.selectbox("Select year", sorted(df['year'].unique()))
     filter_month = df[(df['month']==selected_month) & (df['year']==selected_year)]
     
     filter_month["conversion_rate"]= round((filter_month['avg_amount'] / filter_month['total_count']),2) *100

     state_geojson = requests.get("https://gist.githubusercontent.com/jbrobst/56c13bbbf9d97d187fea01ca62ea5112/raw/e388c4cae20aa53cb5090210a42ebb9b765c0a36/india_states.geojson"
).json()
     #state_geojson["features"][0]["properties"]
     #st.write(sorted([f["properties"]["ST_NM"] for f in state_geojson["features"]]))
     filter_month['state'] = filter_month['state'].str.replace('-', ' ', regex=False).str.title().str.strip()

     filter_month['state'] = filter_month['state'].replace({
         "Andaman & Nicobar Islands": "Andaman & Nicobar",
         "Dadra & Nagar Haveli & Daman & Diu": "Dadra And Nagar Haveli And Daman And Diu",
         "Jammu & Kashmir": "Jammu & Kashmir",  # keep same
         "Tamil Nadu": "Tamil Nadu",
         "Delhi": "Delhi",  # keep
      })
     #st.write(df)
     
     fig = px.choropleth(
    filter_month,
    geojson=state_geojson,
    featureidkey="properties.ST_NM",
    locations="state",
    color="conversion_rate",  
    color_continuous_scale="RdBu", 
    title=f"Insurance Conversion Rate by State (India)<br><sup>Year: {selected_year} | Month: {selected_month}</sup>"
    )

     fig.update_geos(fitbounds="locations", visible=False)

     fig.update_layout(
         title_x=0.5,         # center the title
         margin={"r":0, "t":40, "l":0, "b":0}
      )

     fig.update_layout(
         coloraxis_colorbar=dict(
            title="Conversion Rate (%)"
         )
      )

     st.plotly_chart(fig, use_container_width=True)

  with tab2: 
     query = """
             select entityName, sum(amount) as total_amount, sum(count) as total_transaction, year from 
             phonepe.top_transaction group by entityName, year order by year, total_transaction desc;
             """
     df = pd.read_sql(query, db_connection)
     selected_year = st.selectbox("Year",df['year'].unique())
     filter_year = df[df['year']==selected_year]
     filter_year = filter_year.sort_values(by='total_transaction', ascending=False)
     filter_year = filter_year.head(5)
     fig, axes = plt.subplots(1,2,figsize = (16,6))
     sns.barplot(data = filter_year, x='entityName',
                  y='total_transaction', color='orange', ax= axes[0])
     axes[0].set_title(f"Top 5 Entities by Total Transactions\nYear: {selected_year}",
    fontsize=14,pad=15)
     axes[0].set_xlabel("Entity Name", fontsize=14)
     axes[0].set_ylabel("Total Transaction", fontsize=14)
     axes[0].tick_params(axis='x', labelsize=14, rotation=45)
     axes[0].tick_params(axis='y', labelsize=14)
   
     sns.barplot(data = filter_year, x='entityName', y='total_amount',color='green', ax=axes[1])
     axes[1].set_title(f"Top 5 Entities by Total Amount\nYear: {selected_year}",
    fontsize=14,pad=15)
     axes[1].set_xlabel("Entity Name", fontsize=14)
     axes[1].set_ylabel("Total Amount", fontsize=14)
     axes[1].tick_params(axis='x', labelsize=14, rotation= 45)
     axes[1].tick_params(axis='y', labelsize=14)
     st.pyplot(fig)

if panel == "USER":
   user_analysis = st.selectbox("Select User Analysis", ["Device Dominance", "User Engagement Analysis",
                                                      "State Wise RegisterdUsers"])
   #col1, col2, col3 = st.columns([1,1,1], gap = "large", vertical_alignment='center', border = True)
       
   #with col1:
   if "Device Dominance" in user_analysis:
         query = """
              select brand, sum(count) as total_users, 
              round(sum(count)*100 / sum(sum(count)) over(partition by year), 2) as market_share, year 
              from phonepe.aggregate_user group by brand,year order by year, market_share desc;
              """
         df = pd.read_sql(query, db_connection)
         select_brand = st.selectbox("Select Brand", df['brand'].unique())
         filter_brand = df[df['brand'] == select_brand]
         filter_brand = filter_brand.sort_values(by = 'market_share', ascending = False)
         pie_data = (filter_brand.groupby('year')['market_share'].sum().reset_index()) 
         fig = px.pie(
            pie_data,
            names = 'year',
            values = 'market_share',
            title ="Device Dominance Analysis"
         )
         fig.update_layout(legend_title="year")
         st.plotly_chart(fig, use_container_width=True)

   #with col2:
   if 'User Engagement Analysis' in user_analysis:
         query = """
                 select year,
                  round(sum(case when appOpens = 0 then registeredUsers else 0 end)/sum(registeredUsers),2) as Inactive_users,
                  round(sum(case when appOpens > 0 then registeredUsers else 0 end)/sum(registeredUsers),2) as Active_users
                  from phonepe.map_users group by year ;
               """
         df = pd.read_sql(query,db_connection)
         selected_year = st.multiselect("Select Year",df['year'].unique())
         filtered_year = df[df['year'].isin(selected_year)]
         fig = px.line(
            filtered_year,
            x = 'year',
            y = ['Active_users','Inactive_users'],
            title = "Analysis of Users Engagement",
         )
         fig.update_layout(yaxis_title='User Percentage(%)')
         st.plotly_chart(fig, use_container_width=True)

   if "State Wise RegisterdUsers" in user_analysis:
      query = """
             select year, state,
         round(sum(case when appOpens = 0 then registeredUsers else 0 end)/sum(registeredUsers),2) as Inactive_users,
         round(sum(case when appOpens > 0 then registeredUsers else 0 end)/sum(registeredUsers),2) as Active_users
         from phonepe.map_users group by year, state;
         """
      df = pd.read_sql(query, db_connection)
      selected_year = st.selectbox("Select year", sorted(df['year'].unique()))
      filter_year = df[df['year']==selected_year]
     
      state_geojson = requests.get("https://gist.githubusercontent.com/jbrobst/56c13bbbf9d97d187fea01ca62ea5112/raw/e388c4cae20aa53cb5090210a42ebb9b765c0a36/india_states.geojson"
   ).json()
      #state_geojson["features"][0]["properties"]
      #st.write(sorted([f["properties"]["ST_NM"] for f in state_geojson["features"]]))
      filter_year['state'] = filter_year['state'].str.replace('-', ' ', regex=False).str.title().str.strip()

      filter_year['state'] = filter_year['state'].replace({
            "Andaman & Nicobar Islands": "Andaman & Nicobar",
            "Dadra & Nagar Haveli & Daman & Diu": "Dadra And Nagar Haveli And Daman And Diu",
            "Jammu & Kashmir": "Jammu & Kashmir",  # keep same
            "Tamil Nadu": "Tamil Nadu",
            "Delhi": "Delhi",  # keep
         })
      #st.write(df)

      col1, col2 = st.columns(2)

      with col1:
         fig_active = px.choropleth(
            filter_year,
            geojson=state_geojson,
            featureidkey="properties.ST_NM",
            locations="state",
            color="Active_users",
            color_continuous_scale="Greens",
            title="Active Users"
         )
         fig_active.update_geos(fitbounds="locations", visible=False)
         st.plotly_chart(fig_active)

      with col2:
         fig_inactive = px.choropleth(
            filter_year,
            geojson=state_geojson,
            featureidkey="properties.ST_NM",
            locations="state",
            color="Inactive_users",
            color_continuous_scale="Reds",
            title="Inactive Users"
         )
         fig_inactive.update_geos(fitbounds="locations", visible=False)
         st.plotly_chart(fig_inactive)
      
      # fig = px.choropleth(
      # filter_year,
      # geojson=state_geojson,
      # featureidkey="properties.ST_NM",
      # locations="state",
      # color="Active_users",  
      # hover_name = "state",
      # hover_data = {
      #    'Active_users' : ":.2%",
      #    'Inactive_users' : ":.2%"
      # },
      # color_continuous_scale="Viridis", 
      # title=f"State-Wise Analysis of Active and Inactive Users by Year {selected_year}"
      # )

      # fig.update_geos(fitbounds="locations", visible=False)

      # fig.update_layout(
      #       title_x=0.5,         # center the title
      #       margin={"r":0, "t":40, "l":0, "b":0}
      #    )

      # fig.update_layout(
      #       coloraxis_colorbar=dict(
      #          title="Active and Inactive Users(%)",
      #          tickformat = ".0%"
      #       )
      #    )

      # st.plotly_chart(fig, use_container_width=True)









