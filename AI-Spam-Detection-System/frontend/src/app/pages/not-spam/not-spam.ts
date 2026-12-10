
import {
  Component,
  OnInit,
  ChangeDetectorRef
} from '@angular/core';

import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';

@Component({
  selector: 'app-not-spam',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './not-spam.html',
  styleUrl: './not-spam.css'
})
export class NotSpam implements OnInit {

  private apiUrl = 'http://localhost:5000/api/gmail';

  emails: any[] = [];
  safeEmails: any[] = [];

  totalSafe = 0;
  loading = false;
  error = '';

  searchTerm = '';

  selectedEmail: any = null;
  detailsLoading = false;
  detailsError = '';

  constructor(
    private http: HttpClient,
    private cdr: ChangeDetectorRef
  ) {}

  ngOnInit(): void {
    this.loadSafeEmails();
  }

  // Load legitimate emails
  loadSafeEmails(): void {

    this.loading = true;
    this.error = '';

    this.cdr.markForCheck();

    this.http.post<any>(
      `${this.apiUrl}/scan`,
      {},
      { withCredentials: true }
    ).subscribe({

      next: (response) => {

        this.loading = false;

        if (response && response.success) {

          this.emails = Array.isArray(response.emails)
            ? response.emails
            : [];

          this.safeEmails = this.emails.filter(
            email => email.prediction === 'not_spam'
          );

          this.totalSafe = this.safeEmails.length;

        } else {

          this.error =
            response?.error || 'Unable to load legitimate emails.';

          this.safeEmails = [];
          this.totalSafe = 0;
        }

        this.cdr.markForCheck();
      },

      error: (err) => {

        this.loading = false;

        if (err.status === 401) {
          this.error = 'Your session has expired. Please login again.';
        } else if (err.status === 403) {
          this.error = 'Please reconnect your Gmail account.';
        } else {
          this.error =
            err.error?.error || 'Unable to fetch Gmail messages.';
        }

        this.cdr.markForCheck();
      }
    });
  }

  // Search emails
  onSearch(event: Event): void {

    const input = event.target as HTMLInputElement;
    this.searchTerm = input.value;
  }

  // Filter legitimate emails
  get filteredEmails(): any[] {

    const search = this.searchTerm.toLowerCase().trim();

    return this.safeEmails.filter(email => {

      const subject = (email.subject || '').toLowerCase();
      const sender = (email.sender || '').toLowerCase();

      return subject.includes(search) || sender.includes(search);
    });
  }

  // View full email
  viewEmail(email: any): void {

    const messageId = email.id || email.message_id;

    if (!messageId) {

      this.detailsError = 'Email ID not found.';
      this.selectedEmail = { ...email };
      return;
    }

    this.selectedEmail = {
      ...email,
      receiver: '',
      body: ''
    };

    this.detailsLoading = true;
    this.detailsError = '';

    this.cdr.markForCheck();

    this.http.get<any>(
      `${this.apiUrl}/message/${encodeURIComponent(messageId)}`,
      { withCredentials: true }
    ).subscribe({

      next: (response) => {

        this.detailsLoading = false;

        if (response?.success && response.email) {

          this.selectedEmail = {
            ...email,
            ...response.email
          };

        } else {

          this.detailsError =
            response?.error || 'Could not load email details.';
        }

        this.cdr.markForCheck();
      },

      error: (err) => {

        this.detailsLoading = false;

        this.detailsError =
          err.error?.error || 'Unable to load full email details.';

        this.cdr.markForCheck();
      }
    });
  }

  // Close email popup
  closeEmail(): void {

    this.selectedEmail = null;
    this.detailsLoading = false;
    this.detailsError = '';

    this.cdr.markForCheck();
  }
}
