        if ($local_host = 0) { return 400; }
        add_header X-Content-Type-Options nosniff always;
        add_header X-Frame-Options SAMEORIGIN always;
        add_header Referrer-Policy no-referrer always;
        add_header Permissions-Policy "camera=(), microphone=(), geolocation=()" always;

        # Include multipart framing around the application's 10 MiB file.
        client_max_body_size 11m;
        client_header_timeout 15s;
        client_body_timeout 60s;
        keepalive_timeout 30s;
        send_timeout 60s;
        location = /nginx-health {
            access_log off;
            return 200 "ok";
        }
        location / {
            proxy_pass http://streamlit;
            proxy_http_version 1.1;
            proxy_connect_timeout 5s;
            proxy_send_timeout 60s;
            proxy_read_timeout 300s;
            proxy_buffering off;
            proxy_request_buffering off;

            # Only forward browser headers used by Streamlit. Drop arbitrary
            # Forwarded and X-Forwarded-* values supplied by clients.
            proxy_pass_request_headers off;
            proxy_set_header Host $http_host;
            proxy_set_header X-Forwarded-Host $http_host;
            proxy_set_header X-Forwarded-Proto $scheme;
            proxy_set_header X-Forwarded-For $remote_addr;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection $connection_upgrade;
            proxy_set_header Sec-WebSocket-Key $http_sec_websocket_key;
            proxy_set_header Sec-WebSocket-Version $http_sec_websocket_version;
            proxy_set_header Sec-WebSocket-Protocol $http_sec_websocket_protocol;
            proxy_set_header Sec-WebSocket-Extensions $http_sec_websocket_extensions;
            proxy_set_header Origin $http_origin;
            proxy_set_header Cookie $http_cookie;
            proxy_set_header X-Xsrftoken $http_x_xsrftoken;
            proxy_set_header Content-Type $content_type;
            proxy_set_header Accept $http_accept;
            proxy_set_header Accept-Encoding $http_accept_encoding;
            proxy_set_header Range $http_range;
            proxy_set_header User-Agent $http_user_agent;
        }
