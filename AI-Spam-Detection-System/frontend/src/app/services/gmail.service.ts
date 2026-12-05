
import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

@Injectable({
  providedIn: 'root'
})
export class GmailService {

  private apiUrl = 'http://127.0.0.1:5000';

  constructor(private http: HttpClient) {}

  connectGmail(): Observable<any> {
    return this.http.get(
      `${this.apiUrl}/auth/google`,
      { responseType: 'text' }
    );
  }

  getEmails(): Observable<any> {
    return this.http.get(`${this.apiUrl}/emails`);
  }

  getConnectionStatus(): Observable<any> {
    return this.http.get(`${this.apiUrl}/health`);
  }
}
