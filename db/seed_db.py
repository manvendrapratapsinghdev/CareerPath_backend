"""
seed_db.py  – Reads data JSON files and populates the SQLite database.
Run once after init_db.py has created the tables.

Usage:
    python seed_db.py
"""
import json
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH  = os.path.join(BASE_DIR, 'career_path.db')
DATA_DIR = os.path.join(BASE_DIR, '..', 'data')

with open(os.path.join(DATA_DIR, 'streams.json')) as f:
    streams_data = json.load(f)['streams']

with open(os.path.join(DATA_DIR, 'career_paths.json')) as f:
    nodes_data = json.load(f)['nodes']

nodes_by_slug = {n['id']: n for n in nodes_data}

# ---------------------------------------------------------------------------
# Leaf resources – grow this dict as you add more careers.
# Book strings use "Title - Author" format; institutes and sectors are names.
# ---------------------------------------------------------------------------
LEAF_RESOURCES = {
    'sde': {
        'books': ['Clean Code - Robert C. Martin', 'The Pragmatic Programmer', 'Cracking the Coding Interview', 'Design Patterns - Gang of Four'],
        'institutes': ['IITs', 'NITs', 'BITS Pilani', 'VIT', 'IIITs'],
        'job_sectors': ['IT Services (TCS / Infosys / Wipro)', 'Product Companies (Google / Amazon / Microsoft)', 'Startups', 'FinTech', 'EdTech'],
    },
    'data_scientist': {
        'books': ['Hands-On ML with Scikit-Learn & TensorFlow - Geron', 'Python for Data Analysis - McKinney', 'The Data Science Handbook'],
        'institutes': ['IITs (Data Science programs)', 'ISI Kolkata', 'CMI Chennai', 'IISc Bangalore'],
        'job_sectors': ['FAANG', 'Analytics Firms', 'BFSI', 'Healthcare Analytics', 'E-Commerce'],
    },
    'cybersecurity_analyst': {
        'books': ['The Web Application Hacker Handbook', 'Hacking: The Art of Exploitation', 'CEH Study Guide'],
        'institutes': ['IIT Kanpur (Cyber Security)', 'CDAC', 'NIT Trichy'],
        'job_sectors': ['IT Security Firms', 'Government (CERT-IN)', 'BFSI', 'Defence / Para-military'],
    },
    'ias': {
        'books': ['Indian Polity - M. Laxmikanth', 'India Struggle for Independence - Bipan Chandra', 'Certificate Physical Geography - G.C. Leong', 'Indian Economy - Ramesh Singh'],
        'institutes': ['LBSNAA Mussoorie (Training Academy)', 'Drishti IAS', 'Vision IAS', 'Vajiram & Ravi'],
        'job_sectors': ['District Administration', 'State Secretariat', 'Central Government Ministries', 'PSU Boards'],
    },
    'ips': {
        'books': ['Indian Polity - M. Laxmikanth', 'General Studies Manual - McGraw Hill'],
        'institutes': ['SVPNPA Hyderabad (Training)', 'Drishti IAS', 'Vision IAS'],
        'job_sectors': ['State Police', 'Central Police Organisations (CBI, NIA, NSG)', 'Intelligence Bureau', 'CRPF / BSF'],
    },
    'ca_practice': {
        'books': ['ICAI Official Study Material', 'Students Guide to Income Tax - Vinod Singhania', 'Corporate & Allied Laws - Munish Bhandari'],
        'institutes': ['ICAI (Institute of Chartered Accountants of India)', 'Navkar Institute', 'VG Learning Destination'],
        'job_sectors': ['Big 4 (Deloitte / PwC / EY / KPMG)', 'Own CA Firm', 'Corporate Finance Dept', 'Banking Audits'],
    },
    'md_general': {
        'books': ['Harrisons Principles of Internal Medicine', 'Davidson Medicine', 'Kumar & Clark Clinical Medicine'],
        'institutes': ['AIIMS New Delhi', 'PGI Chandigarh', 'CMC Vellore', 'JIPMER Puducherry'],
        'job_sectors': ['Government Hospitals', 'Private Hospitals', 'Research Institutes', 'Health NGOs'],
    },
    'airline_pilot': {
        'books': ['Jeppesen Private Pilot Manual', 'Oxford ATPL Ground Studies Series'],
        'institutes': ['IGRUA (Govt)', 'Bombay Flying Club', 'National Flying Training Institute Gondia'],
        'job_sectors': ['IndiGo', 'Air India', 'SpiceJet', 'Air Asia India', 'International Airlines'],
    },
    'fashion_design': {
        'books': ['The Fashion Designer Handbook', 'Draping for Fashion Design - Hilde Jaffe'],
        'institutes': ['NIFT (all campuses)', 'NID Ahmedabad', 'Pearl Academy', 'Symbiosis Institute of Design Pune'],
        'job_sectors': ['Fashion Houses', 'Retail Brands', 'Bollywood Costume Design', 'Export Houses', 'Freelancing'],
    },
    'film_direction': {
        'books': ['Story - Robert McKee', 'On Filmmaking - Alexander Mackendrick', 'In the Blink of an Eye - Walter Murch'],
        'institutes': ['FTII Pune', 'SRFTI Kolkata', 'Whistling Woods International Mumbai'],
        'job_sectors': ['Bollywood', 'Regional Cinema', 'OTT Platforms (Netflix / Amazon)', 'Ad Films', 'Documentaries'],
    },
    'marketing_manager': {
        'books': ['Kotler on Marketing', 'Influence - Robert Cialdini', 'Building a StoryBrand - Donald Miller'],
        'institutes': ['IIM (MBA Marketing)', 'MICA Ahmedabad', 'XLRI Jamshedpur', 'SP Jain Mumbai'],
        'job_sectors': ['FMCG (HUL / P&G)', 'E-Commerce', 'FinTech', 'Advertising Agencies', 'Startups'],
    },
    'school_teacher': {
        'books': ['How People Learn - NRC', 'The First Days of School - Harry Wong', 'Teaching to Transgress - Bell Hooks'],
        'institutes': ['RIEs (Regional Institutes of Education)', 'DIET', 'State CTEs', 'NCTE Recognised B.Ed Colleges'],
        'job_sectors': ['Central Schools (KVS / NVS)', 'State Government Schools', 'Private / CBSE Schools', 'International Schools (IB / IGCSE)'],
    },
    'data_analyst': {
        'books': ['Python for Data Analysis - Wes McKinney', 'The Data Warehouse Toolkit - Kimball', 'Storytelling with Data - Cole Nussbaumer'],
        'institutes': ['IISc Bangalore', 'IITs (Statistics Dept)', 'ISI Kolkata', 'Coursera / edX MicroMasters'],
        'job_sectors': ['BFSI', 'E-Commerce', 'Healthcare', 'Consulting', 'Government Analytics Cells'],
    },
    'investment_banking': {
        'books': ['Investment Banking - Rosenbaum & Pearl', 'The Intelligent Investor - Benjamin Graham', 'Liar Poker - Michael Lewis'],
        'institutes': ['IIM A/B/C (MBA Finance)', 'SP Jain', 'ISB Hyderabad', 'XLRI'],
        'job_sectors': ['Bulge Bracket Banks (Goldman Sachs / JP Morgan)', 'Domestic Banks (Axis / Kotak)', 'PE Firms', 'Venture Capital'],
    },
    'clinical_psychologist': {
        'books': ['Abnormal Psychology - Barlow & Durand', 'DSM-5 Manual', 'The Gift of Therapy - Irvin Yalom'],
        'institutes': ['NIMHANS Bangalore', 'TISS Mumbai', 'Delhi University', 'Christ University Bangalore'],
        'job_sectors': ['Government Mental Health Hospitals', 'Private Clinics', 'Corporate Wellness', 'NGOs', 'Schools & Colleges'],
    },
}

# ---------------------------------------------------------------------------
conn = sqlite3.connect(DB_PATH)
conn.isolation_level = None   # manual transaction control
conn.execute('BEGIN')
cur = conn.cursor()


def _get_or_create(cur, table, name_col, name, extra_cols=None):
    """Return the id of an existing row or insert a new one."""
    cur.execute(f"SELECT id FROM {table} WHERE {name_col} = ?", (name,))
    row = cur.fetchone()
    if row:
        return row[0]
    if extra_cols:
        cols = ', '.join([name_col] + list(extra_cols.keys()))
        placeholders = ', '.join(['?'] * (1 + len(extra_cols)))
        cur.execute(
            f"INSERT INTO {table} ({cols}) VALUES ({placeholders})",
            (name, *extra_cols.values()),
        )
    else:
        cur.execute(f"INSERT INTO {table} ({name_col}) VALUES (?)", (name,))
    return cur.lastrowid


# 1. Streams
slug_to_stream_id = {}
for s in streams_data:
    cur.execute(
        "INSERT INTO streams (slug, name) VALUES (?, ?) "
        "ON CONFLICT(slug) DO UPDATE SET name = excluded.name",
        (s['id'], s['name'])
    )
    cur.execute("SELECT id FROM streams WHERE slug = ?", (s['id'],))
    slug_to_stream_id[s['id']] = cur.fetchone()[0]
print(f"  Streams inserted   : {len(slug_to_stream_id)}")

# 2. Root career nodes (formerly categories) – parent_id = NULL
slug_to_node_id = {}
for s in streams_data:
    stream_id = slug_to_stream_id[s['id']]
    for cat_slug in s['categoryIds']:
        cat_node = nodes_by_slug[cat_slug]
        cur.execute(
            "INSERT INTO career_nodes (slug, stream_id, parent_id, name) VALUES (?, ?, NULL, ?) "
            "ON CONFLICT(slug) DO UPDATE SET name = excluded.name",
            (cat_slug, stream_id, cat_node['name'])
        )
        cur.execute("SELECT id FROM career_nodes WHERE slug = ?", (cat_slug,))
        slug_to_node_id[cat_slug] = cur.fetchone()[0]
print(f"  Root nodes inserted: {len(slug_to_node_id)}")

# 3. Child nodes – BFS
queue = []
for s in streams_data:
    stream_id = slug_to_stream_id[s['id']]
    for cat_slug in s['categoryIds']:
        cat_node = nodes_by_slug[cat_slug]
        for child_slug in cat_node.get('childIds', []):
            queue.append({'slug': child_slug, 'parent': slug_to_node_id[cat_slug], 'stream_id': stream_id})

while queue:
    next_level = []
    for item in queue:
        slug = item['slug']
        if slug in slug_to_node_id:
            continue
        nd = nodes_by_slug.get(slug)
        if not nd:
            continue
        cur.execute(
            "INSERT INTO career_nodes (slug, stream_id, parent_id, name) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(slug) DO UPDATE SET name = excluded.name",
            (slug, item['stream_id'], item['parent'], nd['name'])
        )
        cur.execute("SELECT id FROM career_nodes WHERE slug = ?", (slug,))
        nid = cur.fetchone()[0]
        slug_to_node_id[slug] = nid
        for child_slug in nd.get('childIds', []):
            next_level.append({'slug': child_slug, 'parent': nid, 'stream_id': item['stream_id']})
    queue = next_level
print(f"  All nodes inserted : {len(slug_to_node_id)}")

# 4. Leaf resources (books, institutes, job_sectors via junction tables)
inserted_resources = 0
for slug, res in LEAF_RESOURCES.items():
    nid = slug_to_node_id.get(slug)
    if not nid:
        print(f"  WARNING: '{slug}' not found – skipping resources")
        continue
    for book_str in res.get('books', []):
        parts = book_str.split(' - ', 1)
        title  = parts[0].strip()
        author = parts[1].strip() if len(parts) > 1 else None
        book_id = _get_or_create(cur, 'books', 'title', title, {'author': author} if author else None)
        cur.execute("INSERT OR IGNORE INTO node_books (node_id, book_id) VALUES (?, ?)", (nid, book_id))
    for inst_name in res.get('institutes', []):
        inst_id = _get_or_create(cur, 'institutes', 'name', inst_name)
        cur.execute("INSERT OR IGNORE INTO node_institutes (node_id, institute_id) VALUES (?, ?)", (nid, inst_id))
    for sector_name in res.get('job_sectors', []):
        sector_id = _get_or_create(cur, 'job_sectors', 'name', sector_name)
        cur.execute("INSERT OR IGNORE INTO node_job_sectors (node_id, job_sector_id) VALUES (?, ?)", (nid, sector_id))
    inserted_resources += 1
print(f"  Leaf resources     : {inserted_resources}")

conn.execute('COMMIT')
cur.close()
conn.close()
print("Done – database seeded successfully.")

