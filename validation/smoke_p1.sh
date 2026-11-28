BASE=${1:-http://localhost:5101}
c(){ out=$(curl -s -w "\n%{http_code}" -X $1 -H "Content-Type: application/json" ${TOKEN:+-H "X-Admin-Token: $TOKEN"} ${3:+-d "$3"} "$BASE$2"); printf "%s %s %s\n%s\n" "$(tail -n1 <<<"$out")" "$1" "$2" "$(sed '$d' <<<"$out" | tr -d "\n")"; }
c GET /; c GET /health; c GET /produtos; c GET /produtos/1; c GET "/produtos/busca?q=Mouse"; c GET /produtos/999
c POST /produtos '{"nome":"Livro X","preco":10,"estoque":5,"categoria":"livros"}'; c POST /produtos '{"nome":"X"}'
c PUT /produtos/11 '{"nome":"Livro Y","preco":12,"estoque":5}'; c DELETE /produtos/11
c GET /usuarios; c GET /usuarios/1; c POST /usuarios '{"nome":"A","email":"a@a.com","senha":"x12345"}'
c POST /login '{"email":"admin@loja.com","senha":"admin123"}'; c POST /login '{"email":"admin@loja.com","senha":"errada"}'
c POST /pedidos '{"usuario_id":2,"itens":[{"produto_id":1,"quantidade":1}]}'; c POST /pedidos '{"usuario_id":2,"itens":[{"produto_id":1,"quantidade":9999}]}'
c GET /pedidos; c GET /pedidos/usuario/2; c PUT /pedidos/1/status '{"status":"aprovado"}'; c PUT /pedidos/1/status '{"status":"xx"}'; c GET /relatorios/vendas
c POST /admin/query '{"sql":"SELECT COUNT(*) AS n FROM produtos"}'; c POST /admin/reset-db
