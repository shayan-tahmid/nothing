#!/bin/sh
# /www/update_l2tp_ip.cgi

echo "Content-type: text/plain"
echo ""

IFACE_UCI="sakib_cli"   # UCI name (from /etc/config/network)
TEST_TARGET="1.1.1.1"   # IP to ping for "Internet Check"

# --- Read Parameters ---
if [ "$REQUEST_METHOD" = "GET" ]; then
    QUERY="$QUERY_STRING"
elif [ "$REQUEST_METHOD" = "POST" ]; then
    read QUERY
fi

IP=$(echo "$QUERY" | sed -n 's/^.*ip=\([^&]*\).*$/\1/p')
FORCE=$(echo "$QUERY" | sed -n 's/^.*force=\([^&]*\).*$/\1/p')

# --- Validate IP ---
if ! echo "$IP" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$'; then
    echo "Error: Invalid or missing IP address."
    exit 1
fi

# --- Logic for FORCE flag ---
if [ "$FORCE" = "1" ]; then
    echo "Force flag received. Performing sanity check..."
    sleep 3
    
    # Check if the interface exists in the system before pinging
    if ifconfig "l2tp-$IFACE_UCI" >/dev/null 2>&1; then
        # Force ping through the L2TP tunnel specifically
        if ping -I "l2tp-$IFACE_UCI" -c 2 -W 5 "$TEST_TARGET" >/dev/null 2>&1; then
            echo "Ping $TEST_TARGET success via l2tp-$IFACE_UCI. No thanks, I am online."
            exit 0
        else
            echo "Ping failed on l2tp-$IFACE_UCI. Connection is stale."
        fi
    else
        echo "Interface l2tp-$IFACE_UCI not found in system."
    fi
    
    echo "Restarting xl2tpd for $IFACE_UCI..."
    ifdown "$IFACE_UCI"
    sleep 1
    ifup "$IFACE_UCI"
    exit 0
fi

# --- Standard Logic (IP Change Check) ---
CURRENT_PEER_IP=$(uci get network.$IFACE_UCI.server 2>/dev/null)

if [ "$CURRENT_PEER_IP" = "$IP" ]; then
    echo "Peer IP matches $IP. Verifying status..."
    
    # Use ifstatus to check if the tunnel actually has an IP assigned
    ASSIGNED_IP=$(ifstatus "$IFACE_UCI" | jsonfilter -e '@["ipv4-address"][0].address')

    if [ -n "$ASSIGNED_IP" ]; then
        echo "Interface '$IFACE_UCI' is active with IP: $ASSIGNED_IP. No restart required."
        exit 0
    fi
    echo "Interface is UP but has no IP. Restarting..."
fi

# --- Apply New IP and Restart ---
uci set network.$IFACE_UCI.server="$IP"
uci commit network
ifdown "$IFACE_UCI"
sleep 1
ifup "$IFACE_UCI"

echo "L2TP server updated to: $IP"
echo "Interface $IFACE_UCI restarted."
