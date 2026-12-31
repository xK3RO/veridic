# Runs Veridic on Linux. See README.md.
ARG IMAGE=swift:6.4-noble
FROM $IMAGE
RUN apt-get update && apt-get install -y python3 && rm -rf /var/lib/apt/lists/*
# LLDB's Python module needs Swift's own libraries
ENV LD_LIBRARY_PATH=/usr/lib/swift/linux:/usr/lib/swift/host/compiler
WORKDIR /veridic
