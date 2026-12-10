
import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

@Injectable({
  providedIn: 'root'
})
export class AuthService {

  private apiUrl = 'http://localhost:5000/api/auth';

  constructor(private http: HttpClient) {}

  login(data: {
    email: string;
    password: string;
  }): Observable<any> {

    return this.http.post(
      `${this.apiUrl}/login`,
      data,
      {
        withCredentials: true
      }
    );
  }

  register(data: {
    name: string;
    email: string;
    password: string;
  }): Observable<any> {

    return this.http.post(
      `${this.apiUrl}/register`,
      data,
      {
        withCredentials: true
      }
    );
  }

  getCurrentUser(): Observable<any> {

    return this.http.get(
      `${this.apiUrl}/me`,
      {
        withCredentials: true
      }
    );
  }

  logout(): Observable<any> {

    return this.http.post(
      `${this.apiUrl}/logout`,
      {},
      {
        withCredentials: true
      }
    );
  }
}
