-- Assets still in the company (active or under maintenance), with useful life by category
SELECT a.plaqueta, a.descricao, a.categoria, a.setor, a.unidade, a.cidade, a.uf,
       a.data_aquisicao, a.valor_aquisicao, a.estado_conservacao, a.status,
       c.vida_util_anos
FROM ativos AS a
JOIN categorias AS c ON c.categoria = a.categoria
WHERE a.status <> 'Baixado'
  AND a.data_aquisicao <= :ref;
