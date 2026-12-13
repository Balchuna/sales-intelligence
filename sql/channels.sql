-- One row per opportunity before grouping. First outbound channel per company.
-- Observe days 0..29 only, excluding immature cohorts. Include prior prospecting time.
WITH firsts AS (
 SELECT o.company,c.channel,c.day AS start,
 row_number() OVER(PARTITION BY o.company ORDER BY c.day,c.id) AS rn
 FROM contacts c JOIN opportunities o ON c.opp=o.id WHERE c.kind='Contato'
), cohort AS (
 SELECT o.id,o.company,f.channel,start,date(start,'+30 days') AS cutoff
 FROM opportunities o JOIN firsts f ON o.company=f.company AND rn=1
 WHERE date(start,'+29 days')<=:today
), facts AS (
 SELECT c.*,
 EXISTS(SELECT 1 FROM contacts WHERE opp=c.id AND kind='Resposta' AND day>=c.start AND day<c.cutoff) replied,
 EXISTS(SELECT 1 FROM proposals WHERE opp=c.id AND day>=c.start AND day<c.cutoff) quoted,
 EXISTS(SELECT 1 FROM proposals WHERE opp=c.id AND day>=c.start AND accepted<c.cutoff) won,
 (SELECT SUM(cents) FROM payments WHERE opp=c.id AND day>=c.start AND day<c.cutoff) paid,
 (SELECT SUM(minutes) FROM hours WHERE opp=c.id AND day<c.cutoff) minutes,
 (SELECT MIN(day) FROM payments WHERE opp=c.id AND day>=c.start AND day<c.cutoff) first_cash
 FROM cohort c
), delays AS (
 SELECT channel,company,MIN(julianday(first_cash)-julianday(start)) days FROM facts
 WHERE first_cash IS NOT NULL GROUP BY channel,company
), ranked AS (
 SELECT *, row_number() OVER(PARTITION BY channel ORDER BY days) n,count(*) OVER(PARTITION BY channel) size
 FROM delays
), medians AS (
 SELECT channel,AVG(days) median_days FROM ranked WHERE n IN ((size+1)/2,(size+2)/2) GROUP BY channel
)
SELECT f.channel,COUNT(DISTINCT company) companies,COUNT(DISTINCT CASE WHEN replied THEN company END) replies,
 SUM(quoted) quotes,SUM(won) wins,COALESCE(SUM(paid),0) paid,COALESCE(SUM(minutes),0) minutes,
 ROUND(COALESCE(SUM(paid),0)*60.0/NULLIF(SUM(minutes),0)) hourly, m.median_days
FROM facts f LEFT JOIN medians m ON f.channel=m.channel GROUP BY f.channel ORDER BY companies DESC,f.channel;
