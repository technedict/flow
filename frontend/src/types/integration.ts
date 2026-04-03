export interface Integration {
  id: string;
  team_id: string;
  provider: string;
  enabled: boolean;
  created_at: string;
}

export interface Webhook {
  id: string;
  team_id: string;
  url: string;
  events: string[];
  enabled: boolean;
  created_at: string;
}

export interface ApiKey {
  id: string;
  team_id: string;
  name: string;
  key_prefix: string;
  scope: string;
  created_at: string;
  revoked: boolean;
}

export interface ApiKeyCreated extends ApiKey {
  key: string;
}
