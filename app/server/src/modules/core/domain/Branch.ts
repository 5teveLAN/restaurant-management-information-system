export type BusinessStatus = 'OPEN' | 'CLOSED';

export interface BranchProps {
  branchId: number;
  name: string;
  address: string;
  phone: string;
  businessStatus?: BusinessStatus;
}

/** D002 Branch 分店 */
export class Branch {
  branchId: number;
  name: string;
  address: string;
  phone: string;
  businessStatus: BusinessStatus;

  constructor({ branchId, name, address, phone, businessStatus = 'OPEN' }: BranchProps) {
    this.branchId = branchId;
    this.name = name;
    this.address = address;
    this.phone = phone;
    this.businessStatus = businessStatus;
  }

  openBranch(): void {
    this.businessStatus = 'OPEN';
  }

  closeBranch(): void {
    this.businessStatus = 'CLOSED';
  }

  updateBranchInfo(address?: string, phone?: string): void {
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
