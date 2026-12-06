#!/usr/bin/env bash
# uso: sched.sh <Metodo> '<json>'   (precisa de port-forward do controller na 8083 e dos .proto do kagent em ./proto)
# Metodos: CreateScheduledRun, GetScheduledRun, ListScheduledRuns, UpdateScheduledRun, DeleteScheduledRun,
#          TriggerScheduledRun, ListScheduledRunExecutions
cd "$(dirname "$0")"; P="$(pwd)/proto"
exec grpcurl -plaintext -import-path "$P" -proto "$P/kagent/api/v1/scheduled_runs.proto" -d "$2" localhost:8083 "kagent.api.v1.ScheduledRunService/$1"
