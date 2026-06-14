// User affiliation types

export interface AffiliationResponse {
  id: string
  user_id: string
  institution: string
  college: string
  department: string
  student_id: string | null
  created_at: string
  updated_at: string
}

export interface AffiliationUpdateRequest {
  institution: string
  college: string
  department: string
  student_id: string | null
}
