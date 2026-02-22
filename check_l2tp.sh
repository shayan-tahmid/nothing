#!/bin/sh
# /root/check_l2tp.sh
# This script is designed to run every 1 minute via crontab.
L2TP_IF="sakib_cli"
PPPOE_IF="wan"
log() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1"
}
log "Running L2TP health-check..."
# --- Check L2TP interface status ---
IFSTATE=$(ifstatus "$L2TP_IF" 2>/dev/null | grep -o '"up": true')
ASSIGNED_IP=$(ifstatus "$L2TP_IF" 2>/dev/null \
    | grep -A3 '"ipv4-address"' \
    | grep '"address"' \
    | sed 's/.*"address": "\(.*\)".*/\1/')
if [ -n "$IFSTATE" ] && [ -n "$ASSIGNED_IP" ]; then
    log "L2TP '$L2TP_IF' is UP with IP: $ASSIGNED_IP"
    exit 0
fi
log "L2TP is DOWN or NO IP assigned. Starting recovery sequence..."
# -----------------------------
# Step 1 — Restart PPPoE
# -----------------------------
log "Bringing PPPoE down..."
ifdown "$PPPOE_IF" 2>/dev/null
sleep 3
log "Bringing PPPoE up..."
ifup "$PPPOE_IF" 2>/dev/null
sleep 3
# -----------------------------
# Step 2 — Restart L2TP
# -----------------------------
log "Bringing L2TP down..."
ifdown "$L2TP_IF" 2>/dev/null
sleep 3
log "Bringing L2TP up..."
ifup "$L2TP_IF" 2>/dev/null
log "Recovery actions executed."
exit 0
