
import { Component } from '@angular/core';
import { HttpClient } from '@angular/common/http';

@Component({
  selector: 'app-connection',
  standalone: true,
  imports: [],
  templateUrl: './connection.html',
  styleUrl: './connection.css'
})
export class Connection {

  isConnecting = false;

  constructor(private http: HttpClient) {}

  connectGmail(): void {

    if (this.isConnecting) {
      return;
    }

    this.isConnecting = true;

    this.http.get<any>(
      'http://localhost:5000/api/gmail/connect',
      { withCredentials: true }
    ).subscribe({

      next: (response) => {
        if (response.success && response.authorization_url) {
          window.location.href = response.authorization_url;
        } else {
          this.isConnecting = false;
          alert(response.error || 'Gmail connection failed.');
        }
      },

      error: (error) => {
        this.isConnecting = false;
        alert(error.error?.error || 'Gmail connection failed.');
        console.error(error);
      }

    });
  }
}
