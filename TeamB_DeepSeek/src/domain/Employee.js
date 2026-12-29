/** D003 Employee 員工 */
export class Employee {
  constructor({ employeeId, branchId, name, contact, hiredAt, employmentStatus = 'EMPLOYED' }) {
    this.employeeId = employeeId;
    this.branchId = branchId;
    this.name = name;
    this.contact = contact;
    this.hiredAt = String(hiredAt).slice(0, 10);
    this.employmentStatus = employmentStatus;
  }

  updateEmployeeInfo(name, contact) {
    if (name !== undefined) this.name = name;
    if (contact !== undefined) this.contact = contact;
  }

  resign() {
    this.employmentStatus = 'RESIGNED';
  }

  rehire() {
    this.employmentStatus = 'EMPLOYED';
  }

  isEmployed(date) {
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
