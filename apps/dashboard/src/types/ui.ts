export interface ThemeConfig {
  cssVariables: {
    light: Record<string, string>
    dark?: Record<string, string>
  }
}
