import { api } from './api';
import type { Farmer, FarmerCreate, FarmerUpdate } from '../types';

export const farmerService = {
  async listFarmers(): Promise<Farmer[]> {
    return api.get<Farmer[]>('/farmers');
  },

  async getFarmer(id: number): Promise<Farmer> {
    return api.get<Farmer>(`/farmers/${id}`);
  },

  async createFarmer(payload: FarmerCreate): Promise<Farmer> {
    return api.post<Farmer>('/farmers', payload);
  },

  async updateFarmer(id: number, payload: FarmerUpdate): Promise<Farmer> {
    return api.put<Farmer>(`/farmers/${id}`, payload);
  },

  async deleteFarmer(id: number): Promise<void> {
    return api.delete<void>(`/farmers/${id}`);
  },
};
