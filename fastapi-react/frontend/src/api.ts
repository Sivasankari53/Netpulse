export type DeviceType = 'router' | 'switch' | 'server'
export type DeviceStatus = 'online' | 'offline'
export type Role = 'admin' | 'viewer'

export interface Device {
  device_id: string
  name: string
  device_type: DeviceType
  ip_address: string
  status: DeviceStatus
}

export interface DeviceSummary {
  total_devices: number
  online_count: number
  offline_count: number
  device_types: string[]
}

export interface UserProfile {
  id: number
  username: string
  role: Role
  is_active: boolean
}

export interface Alert {
  id: number
  device_id: string
  message: string
  timestamp: string
}

export interface DeviceAnalytics {
  total_devices: number
  online_count: number
  offline_count: number
  devices_by_type: Array<{ device_type: DeviceType; count: number; online: number; offline: number }>
  devices_by_status: Array<{ status: DeviceStatus; count: number }>
  total_alerts: number
  alerts_per_device: Array<{ device_id: string; name: string; alert_count: number }>
  repeated_alert_devices: Array<{ device_id: string; name: string; alert_count: number }>
  latest_alerts: Array<{ id: number; device_id: string; name: string; message: string; timestamp: string }>
}

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message)
    this.name = 'ApiError'
  }
}

export async function api<T>(path: string, token?: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  headers.set('Accept', 'application/json')
  if (init.body) headers.set('Content-Type', 'application/json')
  if (token) headers.set('Authorization', `Bearer ${token}`)
  const response = await fetch(`/api${path}`, { ...init, headers })
  if (!response.ok) {
    let message = `Request failed (${response.status})`
    try {
      const body = await response.json() as { detail?: string }
      if (body.detail) message = body.detail
    } catch {
      // Keep the generic response message when the server does not return JSON.
    }
    throw new ApiError(response.status, message)
  }
  return response.json() as Promise<T>
}