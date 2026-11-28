# Re-scan dos sinais principais do catálogo da skill. Uso: bash validation/catalog_scan.sh <pasta-do-projeto>
cd "$1" || exit 1
X='--exclude-dir=.venv --exclude-dir=node_modules --exclude-dir=.claude --exclude-dir=__pycache__ --exclude-dir=instance'
chk(){ printf '%-52s ' "$1"; out=$(grep -rnE $X --include=*.py --include=*.js "$2" . ); if [ -z "$out" ]; then echo "0"; else echo "$(echo "$out" | wc -l)"; echo "$out" | sed 's/^/    /' | cut -c1-160; fi; }
chk "AP-02 SQL concatenado/f-string/template" "(execute|run|get|all|query)\(\s*(f[\"']|[\"'][^\"']*[\"']\s*\+|\`[^\`]*\\$\{)"
chk "AP-01 segredo literal" "(SECRET_KEY|password|passwd|api[_-]?key|gatewayKey|dbPass)\s*[:=]\s*[\"'][^\"']{6,}[\"']"
chk "AP-04 hash fraco (md5/sha1/base64)" "hashlib\.(md5|sha1)\(|createHash\([\"'](md5|sha1)|badCrypto"
chk "AP-11 debug=True / 0.0.0.0 fixo" "debug\s*=\s*True|host\s*=\s*[\"']0\.0\.0\.0"
chk "AP-16 except: sem tipo" "except\s*:"
chk "AP-17 datetime.utcnow / Query.get" "datetime\.utcnow\(|\.query\.get\("
chk "AP-21 print/console.log" "^\s*print\(|console\.(log|error|warn)\("
chk "AP-05 senha em to_dict/resposta" "[\"'](password|senha)[\"']\s*:\s*(self|row|u|user)"
chk "AP-08 conexão global/global" "^\s*global\s|check_same_thread=False"
chk "AP-12 token fake" "fake-jwt|fake.token"
