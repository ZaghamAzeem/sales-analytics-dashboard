# Emit fixed labels and counts only. Never echo arbitrary container output.
/Application startup complete|database system is ready to accept connections/ { started++ }
/You can now view your Streamlit app/ { started++ }
/Application shutdown complete|Stopping/ { stopped++ }
/ERROR|FATAL|PANIC|Traceback|Exception/ { errors++ }
/WARNING|Warning/ { warnings++ }
END {
    printf "Recent lines=%d startup=%d shutdown=%d error markers=%d warning markers=%d\n", NR, started, stopped, errors, warnings
}
