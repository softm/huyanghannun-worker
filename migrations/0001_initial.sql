CREATE TABLE forests (id TEXT PRIMARY KEY,name TEXT NOT NULL,latitude REAL NOT NULL,longitude REAL NOT NULL,source TEXT NOT NULL);
CREATE TABLE rooms (id TEXT PRIMARY KEY,forest_id TEXT NOT NULL REFERENCES forests(id),name TEXT NOT NULL,capacity INTEGER CHECK(capacity>0));
CREATE TABLE availability_current (room_id TEXT NOT NULL REFERENCES rooms(id),stay_date TEXT NOT NULL,status TEXT NOT NULL CHECK(status IN ('AVAILABLE','WAITLIST','BOOKED','NOT_OPEN','LOTTERY','PRIORITY','CLOSED','UNKNOWN','STALE')),observed_at TEXT NOT NULL,PRIMARY KEY(room_id,stay_date));
CREATE INDEX rooms_forest ON rooms(forest_id);
