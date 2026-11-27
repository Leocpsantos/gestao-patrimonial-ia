-- Asset count by status
SELECT status, COUNT(*) AS qtd FROM ativos GROUP BY status;
