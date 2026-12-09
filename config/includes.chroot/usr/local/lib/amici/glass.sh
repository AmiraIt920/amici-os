# Стекло Amici: запуск композитора picom по настройкам профиля. Подключается из amici-start и amici-glass-apply:
#   . /usr/local/lib/amici/glass.sh; amici_glass_start
# Выставляет AMICI_GLASS (1: picom работает) и AMICI_GLASS_APPS (1: размываются и окна ленты и чатов).
amici_glass_start() {
  export AMICI_GLASS=0 AMICI_GLASS_APPS=0
  echo 0 > /tmp/amici-glass-apps
  D="$HOME/.config/amici"; mkdir -p "$D"
  # из профиля: стекло включено? сила размытия 1..3
  set -- $(python3 - <<'PY'
import json, os
try:
    p = json.load(open(os.path.expanduser("~/.config/amici/profile.json")))
except Exception:
    p = {}
tr = p.get("transparency"); tr = 75 if tr is None else int(tr)
op = max(55, min(100, round(100 - tr * 0.25)))
print(0 if p.get("glass") is False else 1, int(p.get("glass_blur") or 2), op, min(100, op + 7))
PY
)
  ON="${1:-1}"; LEV="${2:-2}"; OP="${3:-82}"; OPA="${4:-89}"
  [ "$ON" = 1 ] || return 0
  [ -f "$D/noglass" ] && return 0
  command -v picom >/dev/null 2>&1 || return 0
  case "$LEV" in 1) S=3 ;; 3) S=12 ;; *) S=7 ;; esac
  sed -e "s/^blur-strength = .*/blur-strength = $S;/" -e "s/@OPA@/$OPA/" -e "s/@OP@/$OP/" /usr/share/amici/picom.conf > "$D/picom.conf"
  sed -e "s/^blur-strength = .*/blur-strength = $S;/" -e "s/@OPA@/$OPA/" -e "s/@OP@/$OP/" /usr/share/amici/picom-basic.conf > "$D/picom-basic.conf"
  picom --config "$D/picom.conf" >/tmp/amici-picom.log 2>&1 &
  PC=$!
  sleep 1.5
  if kill -0 "$PC" 2>/dev/null; then
    export AMICI_GLASS=1 AMICI_GLASS_APPS=1; echo 1 > /tmp/amici-glass-apps
  else
    # полный конфиг не принят: запасной (стекло только у дока и меню)
    picom --config "$D/picom-basic.conf" >>/tmp/amici-picom.log 2>&1 &
    PC=$!
    sleep 1.5
    if kill -0 "$PC" 2>/dev/null; then export AMICI_GLASS=1; fi
  fi
}
