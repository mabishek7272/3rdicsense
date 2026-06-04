// Global type declarations for missing type definitions

declare module '@babel/traverse' {
  const traverse: any;
  export default traverse;
}

declare module 'd3-array' {
  export const extent: any;
  export const max: any;
  export const min: any;
  export const bisector: any;
  // Add other d3-array exports as needed
}

declare module 'd3-color' {
  export const color: any;
  export const rgb: any;
  export const hsl: any;
  // Add other d3-color exports as needed
}

declare module 'd3-ease' {
  export const easeLinear: any;
  export const easeQuad: any;
  export const easeCubic: any;
  // Add other d3-ease exports as needed
}

// JSX Component declarations
declare module '*.jsx' {
  const Component: React.ComponentType<any>;
  export = Component;
}

// Add any other missing module declarations here
