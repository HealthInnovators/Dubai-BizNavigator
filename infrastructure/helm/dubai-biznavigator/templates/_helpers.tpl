{{- define "dbn.fullname" -}}
{{- .Release.Name | default "dubai-biznavigator" | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{- define "dbn.labels" -}}
app.kubernetes.io/name: {{ include "dbn.fullname" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
data-residency: {{ .Values.global.region }}
{{- end -}}
