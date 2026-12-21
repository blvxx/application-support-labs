-- Deterministic fixture assertions. All records are synthetic.
DO $$
DECLARE total_agents INTEGER; total_tickets INTEGER; resolved_tickets INTEGER; responded_tickets INTEGER;
BEGIN
    SELECT COUNT(*) INTO total_agents FROM agents;
    SELECT COUNT(*), COUNT(*) FILTER (WHERE status='resolved'),
           COUNT(*) FILTER (WHERE first_response_at IS NOT NULL)
    INTO total_tickets, resolved_tickets, responded_tickets FROM tickets;
    IF total_agents <> 4 THEN RAISE EXCEPTION 'Expected 4 synthetic agents, found %', total_agents; END IF;
    IF total_tickets <> 20 THEN RAISE EXCEPTION 'Expected 20 synthetic tickets, found %', total_tickets; END IF;
    IF resolved_tickets <> 13 THEN RAISE EXCEPTION 'Expected 13 resolved synthetic tickets, found %', resolved_tickets; END IF;
    IF responded_tickets <> 18 THEN RAISE EXCEPTION 'Expected 18 responded synthetic tickets, found %', responded_tickets; END IF;
    IF EXISTS (
        SELECT 1 FROM tickets
        WHERE (first_response_at IS NOT NULL AND first_response_at < created_at)
           OR (resolved_at IS NOT NULL AND resolved_at < created_at)
           OR (resolved_at IS NOT NULL AND first_response_at IS NULL)
           OR (resolved_at IS NOT NULL AND first_response_at > resolved_at)
           OR (status = 'resolved' AND resolved_at IS NULL)
           OR (status IN ('open','pending') AND resolved_at IS NOT NULL)
    ) THEN
        RAISE EXCEPTION 'Synthetic ticket fixture contains a chronology or state inconsistency';
    END IF;
    RAISE NOTICE 'Analytics fixture gate passed: % agents, % tickets, % resolved, % responded',
        total_agents, total_tickets, resolved_tickets, responded_tickets;
END
$$;
