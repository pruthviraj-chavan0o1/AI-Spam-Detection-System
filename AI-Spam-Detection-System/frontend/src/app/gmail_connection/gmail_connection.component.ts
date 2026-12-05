
import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { GmailService } from '../services/gmail.service';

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

  constructor(private gmailService: GmailService) {}

  connectGmail(): void {
    this.loading = true;
    this.message = 'Redirecting to Google...';

    // Start OAuth by navigating the browser to Flask.
    window.location.href =
      'http://127.0.0.1:5000/auth/google';
  }
}
