import React from "react";
import {
  CheckCircle2,
  HelpCircle,
  XCircle,
  AlertTriangle,
  Database,
  Clock,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";

export function EligibilityBadge({
  status,
}: {
  status: "eligible" | "likely_eligible" | "uncertain" | "not_eligible" | string;
}) {
  if (status === "eligible") {
    return (
      <Badge variant="positive">
        <CheckCircle2 className="h-3 w-3" />
        Eligible
      </Badge>
    );
  }
  if (status === "likely_eligible") {
    return (
      <Badge variant="default">
        <CheckCircle2 className="h-3 w-3" />
        Likely eligible
      </Badge>
    );
  }
  if (status === "not_eligible") {
    return (
      <Badge variant="danger">
        <XCircle className="h-3 w-3" />
        Not eligible
      </Badge>
    );
  }
  return (
    <Badge variant="warning">
      <HelpCircle className="h-3 w-3" />
      Uncertain
    </Badge>
  );
}

export function ProvenanceBadge({
  isDemoData,
  sourcePlatform,
  verificationStatus,
}: {
  isDemoData: boolean;
  sourcePlatform: string;
  verificationStatus: string;
}) {
  if (isDemoData || verificationStatus === "sample") {
    return (
      <Badge variant="sample" title="Illustrative fictional sample record">
        <AlertTriangle className="h-3 w-3" />
        Sample listing
      </Badge>
    );
  }
  if (verificationStatus === "verified") {
    return (
      <Badge variant="positive" title={`Synced from ${sourcePlatform}`}>
        <Database className="h-3 w-3" />
        Live · {sourcePlatform}
      </Badge>
    );
  }
  return (
    <Badge variant="neutral">
      <Database className="h-3 w-3" />
      {sourcePlatform} · {verificationStatus.replace("_", " ")}
    </Badge>
  );
}

export function ExpiredBadge() {
  return (
    <Badge variant="danger">
      <Clock className="h-3 w-3" />
      Closed / Expired
    </Badge>
  );
}
