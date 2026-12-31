// 其他模組只能透過本檔公開的函式使用 core 模組
export { createEmployeeService, ServiceError } from './service.ts';
export type {
  Actor,
  CreateEmployeeData,
  UpdateEmployeeData,
  EmployeeService,
} from './service.ts';
export { createEmployeeRouter } from './routes.ts';
export { authenticate } from './auth.ts';
export { createPgRepository, createMemoryRepository } from './repository.ts';
export type { Repository, MemoryRepository, InsertEmployeeInput, ListEmployeesFilter } from './repository.ts';
export { Branch } from './domain/Branch.ts';
export { Employee } from './domain/Employee.ts';
export { EmployeeRole } from './domain/EmployeeRole.ts';
export { HeadOffice } from './domain/HeadOffice.ts';
export { Role } from './domain/Role.ts';
