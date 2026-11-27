-- Asset count by status
SELECT status, COUNT(*) AS qtd FROM ativos WHERE data_aquisicao <= :ref GROUP BY status;
