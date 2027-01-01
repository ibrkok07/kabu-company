c=$1
curl -s --max-time 30 -A "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36" -o html/$c.html -w "$c %{http_code} %{size_download}\n" "https://kabutan.jp/stock/kabuka?code=$c&ashi=day&page=1"
sleep 1
