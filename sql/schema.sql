PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS companies(
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, city TEXT NOT NULL, identity TEXT UNIQUE NOT NULL,
 segment TEXT, source TEXT, site TEXT, contact TEXT, link1 TEXT, link2 TEXT, evidence TEXT, grade TEXT,
 score INTEGER, checked TEXT, raw TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS opportunities(
 id INTEGER PRIMARY KEY, company INTEGER REFERENCES companies NOT NULL, offer TEXT NOT NULL,
 stage TEXT NOT NULL DEFAULT 'Em revisão', task TEXT, due TEXT, draft TEXT, priority INTEGER NOT NULL,
 version INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS contacts(
 id INTEGER PRIMARY KEY, opp INTEGER REFERENCES opportunities NOT NULL, day TEXT NOT NULL,
 kind TEXT NOT NULL, channel TEXT NOT NULL, note TEXT);
CREATE TABLE IF NOT EXISTS proposals(
 id INTEGER PRIMARY KEY, opp INTEGER REFERENCES opportunities NOT NULL, day TEXT NOT NULL,
 cents INTEGER NOT NULL CHECK(cents>0), accepted TEXT);
CREATE TABLE IF NOT EXISTS payments(
 id INTEGER PRIMARY KEY, opp INTEGER REFERENCES opportunities NOT NULL, day TEXT NOT NULL,
 cents INTEGER NOT NULL CHECK(cents>0));
CREATE TABLE IF NOT EXISTS hours(
 id INTEGER PRIMARY KEY, opp INTEGER REFERENCES opportunities NOT NULL, day TEXT NOT NULL,
 minutes INTEGER NOT NULL CHECK(minutes>0), kind TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS notes(
 id INTEGER PRIMARY KEY, opp INTEGER REFERENCES opportunities NOT NULL, day TEXT NOT NULL, note TEXT NOT NULL);
CREATE UNIQUE INDEX IF NOT EXISTS one_deal ON proposals(opp) WHERE accepted IS NOT NULL;
CREATE VIEW IF NOT EXISTS ledger AS
 WITH deals AS (
    SELECT opp, count(*) versions, sum(CASE WHEN accepted IS NOT NULL THEN cents ELSE 0 END) booked FROM proposals GROUP BY opp
 ), cash AS (
    SELECT opp, sum(cents) paid, min(day) first_cash FROM payments GROUP BY opp
 ), work AS (
    SELECT opp,sum(minutes) minutes FROM hours GROUP BY opp
 ), touch AS (
    SELECT opp,min(CASE WHEN kind='Contato' THEN day END) first_touch,
           min(CASE WHEN kind='Resposta' THEN day END) first_reply FROM contacts GROUP BY opp
 )
 SELECT o.id, COALESCE(versions,0) versions,COALESCE(booked,0) booked,COALESCE(paid,0) paid,
        COALESCE(minutes,0) minutes,first_cash,first_touch,first_reply
 FROM opportunities o LEFT JOIN deals ON o.id=deals.opp LEFT JOIN cash ON o.id=cash.opp
 LEFT JOIN work ON o.id=work.opp LEFT JOIN touch ON o.id=touch.opp;
