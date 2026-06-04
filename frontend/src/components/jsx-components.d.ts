// TypeScript declarations for JSX components

declare module './SimpleCameraSetup' {
  interface SimpleCameraSetupProps {
    onAddAlert?: (alert: any) => void;
  }
  export function SimpleCameraSetup(props: SimpleCameraSetupProps): JSX.Element;
}

declare module './AgentDownload' {
  interface AgentDownloadProps {
    onAddAlert?: (alert: any) => void;
  }
  export function AgentDownload(props: AgentDownloadProps): JSX.Element;
}

declare module './AgentPairing' {
  interface AgentPairingProps {
    onAddAlert?: (alert: any) => void;
  }
  export function AgentPairing(props: AgentPairingProps): JSX.Element;
}

declare module './AgentStatus' {
  interface AgentStatusProps {
    onAddAlert?: (alert: any) => void;
  }
  export function AgentStatus(props: AgentStatusProps): JSX.Element;
}

declare module './CameraViaAgent' {
  interface CameraViaAgentProps {
    onAddAlert?: (alert: any) => void;
  }
  export function CameraViaAgent(props: CameraViaAgentProps): JSX.Element;
}