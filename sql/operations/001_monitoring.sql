-- Long running statements (permission scope depends on role).
SELECT pid,usename,application_name,state,now()-query_start duration,wait_event_type,wait_event,left(query,500) query FROM pg_stat_activity WHERE state<>'idle' AND query_start<now()-interval '30 seconds' ORDER BY query_start;
-- Blocking pairs.
SELECT blocked.pid blocked_pid,blocker.pid blocker_pid,now()-blocked.query_start blocked_for,left(blocked.query,250) blocked_query,left(blocker.query,250) blocker_query FROM pg_stat_activity blocked JOIN LATERAL unnest(pg_blocking_pids(blocked.pid)) b(pid) ON true JOIN pg_stat_activity blocker ON blocker.pid=b.pid;
-- Locks and relation names.
SELECT l.pid,l.locktype,l.mode,l.granted,c.relname FROM pg_locks l LEFT JOIN pg_class c ON c.oid=l.relation WHERE NOT l.granted;
-- pg_stat_statements requires extension enabled by operator; reset/retention policy must be agreed.
-- SELECT query,calls,mean_exec_time,total_exec_time,rows FROM pg_stat_statements ORDER BY total_exec_time DESC LIMIT 20;
