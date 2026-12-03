# Seed the app with SEED_ADMIN_PASSWORD=1234 SEED_USER_PASSWORD=abcd SEED_MANAGER_PASSWORD=pass so the login below matches.
BASE=${1:-http://localhost:5103}
c(){ out=$(curl -s -w "\n%{http_code}" -X $1 -H "Content-Type: application/json" ${TOKEN:+-H "X-Admin-Token: $TOKEN"} ${3:+-d "$3"} "$BASE$2"); printf "%s %s %s\n%s\n" "$(tail -n1 <<<"$out")" "$1" "$2" "$(sed '$d' <<<"$out" | tr -d "\n")"; }
c GET /; c GET /health; c GET /tasks; c GET /tasks/1; c GET /tasks/999; c GET "/tasks/search?q=login"; c GET /tasks/stats
c POST /tasks '{"title":"Nova task","priority":2,"user_id":1,"category_id":1,"due_date":"2026-12-01","tags":["a","b"]}'; c POST /tasks '{"title":"ab"}'
c PUT /tasks/11 '{"status":"done"}'; c DELETE /tasks/11
c GET /users; c GET /users/1; c POST /users '{"name":"Z","email":"z@z.com","password":"abcd1234"}'; c POST /users '{"name":"Z","email":"z@z.com","password":"abcd1234"}'; c POST /users '{"name":"Y","email":"y@y.com","password":"abcd"}'
c PUT /users/4 '{"name":"ZZ"}'; c GET /users/1/tasks; c POST /login '{"email":"joao@email.com","password":"1234"}'; c POST /login '{"email":"joao@email.com","password":"x"}'; c DELETE /users/4
c GET /reports/summary; c GET /reports/user/1; c GET /categories; c POST /categories '{"name":"QA"}'; c PUT /categories/5 '{"color":"#ffffff"}'; c DELETE /categories/5
