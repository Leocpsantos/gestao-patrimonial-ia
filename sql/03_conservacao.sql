-- Condition of assets still in use
SELECT estado_conservacao AS estado, COUNT(*) AS qtd
FROM ativos
WHERE status <> 'Baixado' AND data_aquisicao <= :ref
GROUP BY estado_conservacao
ORDER BY CASE estado_conservacao
    WHEN 'Novo' THEN 1 WHEN 'Bom' THEN 2 WHEN 'Regular' THEN 3
    WHEN 'Ruim' THEN 4 ELSE 5 END;
