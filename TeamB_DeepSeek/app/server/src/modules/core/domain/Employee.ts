export type EmploymentStatus = 'EMPLOYED' | 'RESIGNED';

export interface EmployeeProps {
  employeeId: number;
  branchId: number;
  name: string;
  contact: string;
  hiredAt: string | Date;
  employmentStatus?: EmploymentStatus;
}

/** D003 Employee 員工 */
export class Employee {
  employeeId: number;
  branchId: number;
  name: string;
  contact: string;
  hiredAt: string;
  employmentStatus: EmploymentStatus;

  constructor({
    employeeId,
    branchId,
    name,
    contact,
    hiredAt,
    employmentStatus = 'EMPLOYED',
  }: EmployeeProps) {
    this.employeeId = employeeId;
    this.branchId = branchId;
    this.name = name;
    this.contact = contact;
    this.hiredAt = String(hiredAt).slice(0, 10);
    this.employmentStatus = employmentStatus;
  }

  updateEmployeeInfo(name?: string, contact?: string): void {
    if (name !== undefined) this.name = name;
    if (contact !== undefined) this.contact = contact;
  }

  resign(): void {
    this.employmentStatus = 'RESIGNED';
  }

  rehire(): void {
    this.employmentStatus = 'EMPLOYED';
  }

  isEmployed(date: string | Date): boolean {
    const d = date instanceof Date ? date.toISOString().slice(0, 10) : String(date).slice(0, 10);
    return this.employmentStatus === 'EMPLOYED' && this.hiredAt <= d;
  }

  toJSON() {
    return {
      employeeId: this.employeeId,
      branchId: this.branchId,
      name: this.name,
      contact: this.contact,
      hiredAt: this.hiredAt,
      employmentStatus: this.employmentStatus,
    };
  }
}
