export interface PublicConfig {
  stt: string;
  tts: string;
  llm: string;
  upi: string;
  keys: {
    sarvam: boolean;
    llm: boolean;
  };
}

export interface RiskSignal {
  id: string;
  weight: number;
  matched: string;
}

export interface SimulatedReceipt {
  receipt_id: string;
  payee: string;
  amount: number;
  currency: string;
  bill_type: string | null;
  status: string;
  verified: boolean;
  timestamp: string;
  note: string;
}

export interface TurnResponse {
  intent: string;
  entities: {
    payee: string | null;
    payee_known: boolean;
    amount: number | null;
    bill_type: string | null;
  };
  language: string;
  risk: {
    score: number;
    level: "allow" | "warn" | "block";
    signals: RiskSignal[];
    reason_text: string;
  };
  reply: {
    text: string;
    lang: string;
    ask:
      | "none"
      | "confirm"
      | "second_confirm"
      | "clarify"
      | "clarify_confirm"
      | "phone_pressure_question";
  };
  state: string;
  payment: {
    status: "none" | "ready" | "blocked";
    mode: "none" | "simulated" | "upi_handoff";
    verified: boolean;
    upi_link: string | null;
    simulated_receipt: SimulatedReceipt | null;
  };
  family_alert_id: string | null;
}

export interface FamilyAlert {
  id: string;
  session_id?: string;
  attempted_text: string;
  payee: string;
  amount: number | null;
  risk_score: number;
  signals: RiskSignal[];
  reason_text: string;
  language: string;
  status?: "blocked" | "approved_by_family" | "confirmed_scam";
  resolved_at?: string | null;
  payment?: TurnResponse["payment"] | null;
  confirmation_turn?: TurnResponse | null;
  timestamp: string;
}

export interface SavedPayee {
  id: string;
  name: string;
  display_name: string;
  aliases: string[];
  account_id: string;
}
