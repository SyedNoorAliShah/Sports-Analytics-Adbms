# Sports Analytics: Advanced DBMS and Data Mining

A course project that stores 50,099 international football matches (1872 onwards) in PostgreSQL, applies advanced DBMS concepts, and uses data mining to rate teams, group them and predict match results. A simple Flask web app connects everything.

**Group members:** Sadia Tehreem (F23CSC043), Eiman Ajmal (F23CSC038), Syed Noor Ali Shah (F23CSC047)  
**Supervised by:** Sir Salman Ismail | Salim Habib University

## Advanced DBMS concepts (advanced_dbms.sql)
Indexes and EXPLAIN ANALYZE, view, materialized view, window function (RANK), CTE, stored function (head_to_head), trigger (audit log) and transaction (ROLLBACK).

## Data mining (SportsAnalytics_DataMining.ipynb)
Elo ratings, K-Means clustering (k = 3) and a Random Forest match predictor (59.8% test accuracy).

## Web app (app.py + templates/index.html)
Five tabs: Dashboard, Head-to-Head, Audit Log, Team Groups, Predict.

## How to run
1. Install Python packages: `pip install -r requirements.txt`
2. Create the database and restore the backup:
```
psql -U postgres -c "CREATE DATABASE sports_analytics;"
psql -U postgres -d sports_analytics -f sports_analytics_backup.sql
```
3. Set your PostgreSQL password and start the app:
```
set DB_PASSWORD=your_password
python app.py
```
4. Open http://127.0.0.1:5000

## Dataset
International football results (results.csv) by martj42, available on GitHub and Kaggle.
