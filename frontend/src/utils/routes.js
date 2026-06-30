export const roleRoutes = {
  admin: '/dashboard',
  manager: '/dashboard',
  chef: '/chef/kitchen',
  kitchen_staff: '/kitchen/place-order',
  waiter: '/waiter/tables',
  staff: '/store/receive',
};

export function getDefaultRoute(role) {
  return roleRoutes[role] || '/dashboard';
}

export const roleLabels = {
  admin: 'Admin',
  manager: 'Manager',
  chef: 'Chef',
  kitchen_staff: 'Kitchen Staff',
  waiter: 'Waiter',
  staff: 'Staff',
};
