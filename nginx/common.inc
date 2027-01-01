    server_tokens off;
    client_body_temp_path /tmp/client;
    proxy_temp_path /tmp/proxy;
    fastcgi_temp_path /tmp/fastcgi;
    uwsgi_temp_path /tmp/uwsgi;
    scgi_temp_path /tmp/scgi;

    # Native request errors can include the full URI. Keep process diagnostics
    # on stderr and record request failures through the restricted format.
    error_log /dev/null;
    log_format limited 'status=$status upstream=$upstream_status bytes=$body_bytes_sent seconds=$request_time';
    access_log /dev/stdout limited;

    resolver 127.0.0.11 valid=5s ipv6=off;
    resolver_timeout 2s;
    upstream streamlit {
        zone streamlit 64k;
        server dashboard:8501 resolve;
    }
    map $http_upgrade $connection_upgrade {
        default close;
        websocket upgrade;
    }
    map $http_host $local_host {
        default 0;
        ~*^(localhost|127\.0\.0\.1)(:[0-9]+)?$ 1;
    }
