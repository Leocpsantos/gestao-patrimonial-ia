-- Write-offs per year and reason
SELECT CAST(strftime('%Y', data_baixa) AS INTEGER) AS ano,
       motivo_baixa AS motivo,
       COUNT(*) AS qtd,
       ROUND(SUM(valor_aquisicao), 2) AS valor_aquisicao
FROM ativos
WHERE status = 'Baixado' AND data_baixa <= :ref
GROUP BY ano, motivo
ORDER BY ano, motivo;
