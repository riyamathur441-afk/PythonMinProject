# System Health Checker

A command line utility written in Python that runs a set of health
checks on the machine and reports each one with an OK / WARN / SKIP
status, along with an overall system verdict.

## Features

- Disk space check with a configurable usage threshold
- Memory usage check (reads `/proc/meminfo` on Linux)
- CPU check comparing system load against the available core count
- Network reachability test against a configurable host
- Settings stored in a plain text file and editable from the menu

## Requirements

- Python 3.6 or above
- No external libraries — standard library only

## How to Run
