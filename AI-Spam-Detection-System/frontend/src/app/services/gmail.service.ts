
import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

@Injectable({
  providedIn: 'root'
})
export class GmailService {

  private apiUrl = 'http://localhost:5000/api/gmail';

  constructor(private http: HttpClient) {}

  connectGmail(): Observable<any> {
    return this.http.get(
      `${this.apiUrl}/connect`,
      { withCredentials: true }
    );
  }

  getEmails(): Observable<any> {
    return this.http.get(
      `${this.apiUrl}/emails`,
      { withCredentials: true }
    );
  }

  getConnectionStatus(): Observable<any> {
    return this.http.get(
      `${this.apiUrl}/status`,
      { withCredentials: true }
    );
  }
}
