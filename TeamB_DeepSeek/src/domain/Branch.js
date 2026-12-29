/** D002 Branch 分店 */
export class Branch {
  constructor({ branchId, name, address, phone, businessStatus = 'OPEN' }) {
    this.branchId = branchId;
    this.name = name;
    this.address = address;
    this.phone = phone;
    this.businessStatus = businessStatus;
  }

  openBranch() {
    this.businessStatus = 'OPEN';
  }

  closeBranch() {
    this.businessStatus = 'CLOSED';
  }

  updateBranchInfo(address, phone) {
    if (address !== undefined) this.address = address;
    if (phone !== undefined) this.phone = phone;
  }

  toJSON() {
    return {
      branchId: this.branchId,
      name: this.name,
      address: this.address,
      phone: this.phone,
      businessStatus: this.businessStatus,
    };
  }
}
