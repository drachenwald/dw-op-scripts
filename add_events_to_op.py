from datetime import date
from dateutil.relativedelta import relativedelta
import datetime

import json
#import mysql.connector
import json

import os

# fullcalendar.json is written by slurp into the shared dis-data volume,
# mounted read-only in this container. Falls back to the public URL.
events_json = os.environ.get("EVENTS_JSON", "/srv/dis/data/fullcalendar.json")
events_url = os.environ.get("EVENTS_URL", "https://dis.drachenwald.org/data/fullcalendar.json")

#connect to database
DB_USER = os.environ.get('OP_DB_USER', '')
DB_PWD_FILE = os.environ.get('OP_DB_PASSWORD_FILE', '/run/secrets/op_db_password')
DB_PWD = open(DB_PWD_FILE).read().strip() if os.path.exists(DB_PWD_FILE) else ''
DB_DATABASE = os.environ.get('OP_DB_NAME', '')
DB_HOST = os.environ.get('OP_DB_HOST', '')
PORT = int(os.environ.get('OP_DB_PORT', '3306'))

def connect_db():
    try:
        mysqluser = DB_USER
        mysqlpwd = DB_PWD
        mysqldb = DB_DATABASE
        dbhost = DB_HOST

        db = mysql.connector.connect(user=mysqluser, password=mysqlpwd, host=dbhost, database=mysqldb, port=PORT, autocommit=True)

        return db
    except Exception as e:
        raise ("error: %s - %s - %s" % (dbhost, mysqldb, e))
def do_query(cursor, query, *params):
    cursor.execute(query, params)
    return [tuple(r) for r in cursor.fetchall()]



def close_db(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

#db = connect_db()
#c=db.cursor()

#events_json = 'https://dis.drachenwald.sca.org/data/fullcalendar.json'
#read evebts data
#f = open(events_json)
#data = json.load(f)
#f.close()

import requests

if os.path.exists(events_json):
    with open(events_json) as f:
        data = json.load(f)
else:
    data = requests.get(events_url, timeout=30).json()



#select events

six_months = date.today() + relativedelta(months=-2)
approval_cutoff = six_months.strftime('%Y-%m-%dT%H:%M:%S')

add_lst = {}

for e in (data["pastevents"]):
    approval = e.get("chroniclers_approval")
    status= e.get("process-status")
    name = e.get("event_name")
    start_date=e["start_date"]
    slug = e["slug"]
    if (approval > approval_cutoff or status == "published"):
        add_lst[slug]={"name":name, "slug":slug,"start_date":start_date}

for e in data["calendar"]:
    status= e.get("process-status")
    name = e.get("event-name")
    start_date=e["start-date"]
    slug = e["slug"]
    if (start_date > datetime.datetime.now().strftime('%Y-%m-%dT%H:%M:%S')):
        add_lst[slug]={"name":name, "slug":slug,"start_date":start_date}

for k,v in add_lst.items():
    try:
        name = v.get("name").replace("'", "\\'")
        slug = v.get("slug").replace("'", "\\'")
        start_date = v.get("start_date")
        q = "INSERT INTO events (name, startdate, slug, provenance) SELECT '** check validity ** %s' as name, '%s' as startdate, '%s' as slug, 'automatically added event' as provenance FROM events WHERE (slug = '%s') HAVING COUNT(*) = 0;" %(name,start_date,slug,slug)
        print(q)
    except Exception as e:
        print(e)
