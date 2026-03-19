"""
update_institute_details.py  – Populates city and website for all 52 seeded institutes.

Safe to run multiple times (uses WHERE id = ? so it only updates the target row).

Usage:
    python db/update_institute_details.py
"""

import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH  = os.path.join(BASE_DIR, 'career_path.db')

# (id, city, website)
INSTITUTE_DETAILS = [
    (1,  'Various',          'https://www.iitsystem.ac.in'),
    (2,  'Various',          'https://www.nitcouncil.in'),
    (3,  'Pilani',           'https://www.bits-pilani.ac.in'),
    (4,  'Vellore',          'https://vit.ac.in'),
    (5,  'Various',          'https://iiit.ac.in'),
    (6,  'Various',          'https://www.iitsystem.ac.in'),
    (7,  'Kolkata',          'https://www.isical.ac.in'),
    (8,  'Chennai',          'https://www.cmi.ac.in'),
    (9,  'Bengaluru',        'https://www.iisc.ac.in'),
    (10, 'Kanpur',           'https://www.iitk.ac.in'),
    (11, 'Pune',             'https://www.cdac.in'),
    (12, 'Tiruchirappalli',  'https://www.nitt.edu'),
    (13, 'Mussoorie',        'https://lbsnaa.gov.in'),
    (14, 'New Delhi',        'https://www.drishtiias.com'),
    (15, 'New Delhi',        'https://www.visionias.in'),
    (16, 'New Delhi',        'https://www.vajiramandravi.com'),
    (17, 'Hyderabad',        'https://svpnpa.gov.in'),
    (18, 'New Delhi',        'https://www.icai.org'),
    (19, 'Ahmedabad',        'https://www.navkarinstitute.com'),
    (20, 'Surat',            'https://vgld.in'),
    (21, 'New Delhi',        'https://www.aiims.edu'),
    (22, 'Chandigarh',       'https://pgimer.edu.in'),
    (23, 'Vellore',          'https://www.cmch-vellore.edu'),
    (24, 'Puducherry',       'https://jipmer.edu.in'),
    (25, 'Rae Bareli',       'https://igrua.gov.in'),
    (26, 'Mumbai',           'https://www.bombayfc.com'),
    (27, 'Gondia',           'https://nfti.aviation.gov.in'),
    (28, 'Various',          'https://nift.ac.in'),
    (29, 'Ahmedabad',        'https://www.nid.edu'),
    (30, 'New Delhi',        'https://www.pearlacademy.com'),
    (31, 'Pune',             'https://sid.edu.in'),
    (32, 'Pune',             'https://www.ftii.ac.in'),
    (33, 'Kolkata',          'https://srfti.ac.in'),
    (34, 'Mumbai',           'https://www.whistlingwoods.net'),
    (35, 'Various',          'https://www.iima.ac.in'),
    (36, 'Ahmedabad',        'https://www.mica.ac.in'),
    (37, 'Jamshedpur',       'https://www.xlri.ac.in'),
    (38, 'Mumbai',           'https://www.spjimr.org'),
    (39, 'Various',          'https://ncert.nic.in'),
    (40, 'Various',          'https://ncert.nic.in'),
    (41, 'Various',          'https://ncte.gov.in'),
    (42, 'Various',          'https://ncte.gov.in'),
    (43, 'Various',          'https://www.iitsystem.ac.in'),
    (44, 'Online',           'https://www.coursera.org'),
    (45, 'Various',          'https://www.iima.ac.in'),
    (46, 'Mumbai',           'https://www.spjimr.org'),
    (47, 'Hyderabad',        'https://www.isb.edu'),
    (48, 'Jamshedpur',       'https://www.xlri.ac.in'),
    (49, 'Bengaluru',        'https://nimhans.ac.in'),
    (50, 'Mumbai',           'https://www.tiss.edu'),
    (51, 'New Delhi',        'https://www.du.ac.in'),
    (52, 'Bengaluru',        'https://christuniversity.in'),
    # id 53 (Test Uni) already has city and website – skipped intentionally
]

conn = sqlite3.connect(DB_PATH)
cur  = conn.cursor()

updated = 0
skipped = 0
for inst_id, city, website in INSTITUTE_DETAILS:
    cur.execute(
        'UPDATE institutes SET city = ?, website = ? WHERE id = ?',
        (city, website, inst_id),
    )
    if cur.rowcount:
        updated += 1
    else:
        print(f'  WARNING: id={inst_id} not found – skipped')
        skipped += 1

conn.commit()
conn.close()

print(f'Done — {updated} institutes updated, {skipped} skipped.')
