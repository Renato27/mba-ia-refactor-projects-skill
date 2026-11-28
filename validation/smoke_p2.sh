BASE=${1:-http://localhost:3101}
c(){ out=$(curl -s -w "\n%{http_code}" -X $1 -H "Content-Type: application/json" ${TOKEN:+-H "X-Admin-Token: $TOKEN"} ${3:+-d "$3"} "$BASE$2"); printf "%s %s %s\n%s\n" "$(tail -n1 <<<"$out")" "$1" "$2" "$(sed '$d' <<<"$out" | tr -d "\n")"; }
c POST /api/checkout '{"usr":"Guilherme","eml":"gui@fullcycle.com.br","pwd":"senhaforte","c_id":2,"card":"4111222233334444"}'
c POST /api/checkout '{"usr":"João","eml":"joao@teste.com","pwd":"123","c_id":1,"card":"5111222233334444"}'
c POST /api/checkout '{"usr":"X"}'; c POST /api/checkout '{"usr":"X","eml":"x@x.com","c_id":99,"card":"4111"}'
c GET /api/admin/financial-report; c DELETE /api/users/1; c GET /api/admin/financial-report
