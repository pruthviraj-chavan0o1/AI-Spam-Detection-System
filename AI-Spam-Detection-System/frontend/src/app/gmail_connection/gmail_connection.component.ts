
import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';

@Component({
  selector: 'app-gmail-connection',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './gmail-connection.component.html',
  styleUrls: ['./gmail-connection.component.css']
})
export class GmailConnectionComponent {

  loading = false;
  message = '';

  constructor(private http: HttpClient) {}

  connectGmail(): void {

    if (this.loading) {
      return;
    }

    this.loading = true;
    this.message = 'Connecting to Google...';

    this.http.get<any>(
      'http://localhost:5000/api/gmail/connect',
      {
        withCredentials: true
      }
    ).subscribe({

      next: (response) => {

        if (
          response.success &&
          response.authorization_url
        ) {
          window.location.href = response.authorization_url;
        } else {
          this.loading = false;
          this.message =
            response.error || 'Gmail connection failed.';
        }

      },

      error: (error) => {

        this.loading = false;

        this.message =
          error.error?.error || 'Gmail connection failed.';

        console.error('Gmail connection error:', error);

      }

    });
  }
}
