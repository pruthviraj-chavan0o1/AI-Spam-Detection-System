
import {
  Component,
  OnInit,
  ChangeDetectorRef
} from '@angular/core';

import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';

@Component({
  selector: 'app-inbox',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './inbox.html',
  styleUrl: './inbox.css'
})
export class Inbox implements OnInit {

  private apiUrl = 'http://localhost:5000/api/gmail';

  emails: any[] = [];

  total = 0;
  spam = 0;
  notSpam = 0;
  reviewRequired = 0;

  loading = false;
  error = '';

  // Search and filter
  searchTerm = '';
  selectedFilter = 'all';

  // Full email details
  selectedEmail: any = null;
  detailsLoading = false;
  detailsError = '';

  constructor(
    private http: HttpClient,
    private cdr: ChangeDetectorRef
  ) {}

  ngOnInit(): void {
    this.scanInbox();
  }

  // ==========================================
  // SCAN GMAIL INBOX
  // ==========================================

  scanInbox(): void {

    this.loading = true;
    this.error = '';

    this.cdr.markForCheck();

    this.http.post<any>(
      `${this.apiUrl}/scan`,
      {},
      { withCredentials: true }
    ).subscribe({

      next: (response) => {

        console.log('Inbox scan response:', response);

        this.loading = false;

        if (response && response.success) {

          this.emails = Array.isArray(response.emails)
            ? response.emails
            : [];

          this.total = Number(response.total) || 0;
          this.spam = Number(response.spam) || 0;
          this.notSpam = Number(response.not_spam) || 0;

          this.reviewRequired =
            Number(response.review_required) || 0;

          console.log('Emails loaded:', this.emails.length);

        } else {

          this.emails = [];

          this.error = response?.error || 'Scanning failed.';
        }

        this.cdr.markForCheck();
      },

      error: (err) => {

        this.loading = false;

        console.error('Inbox API error:', err);

        if (err.status === 401) {

          this.error = 'Your session has expired. Please login again.';

        } else if (err.status === 403) {

          this.error = 'Access denied. Please reconnect your Gmail account.';

        } else {

          this.error =
            err.error?.error ||
            'Unable to fetch Gmail messages. Please try again.';
        }

        this.cdr.markForCheck();
      }
    });
  }


  // ==========================================
  // SEARCH EMAILS
  // ==========================================

  onSearch(event: Event): void {

    const input = event.target as HTMLInputElement;

    this.searchTerm = input.value;
  }


  // ==========================================
  // FILTER EMAILS
  // ==========================================

  onFilterChange(event: Event): void {

    const select = event.target as HTMLSelectElement;

    this.selectedFilter = select.value;
  }


  // ==========================================
  // FILTERED EMAIL LIST
  // ==========================================

  get filteredEmails(): any[] {

    return this.emails.filter(email => {

      const search = this.searchTerm.toLowerCase().trim();

      const subject = (email.subject || '').toLowerCase();

      const sender = (email.sender || '').toLowerCase();

      const matchesSearch =
        subject.includes(search) ||
        sender.includes(search);

      const prediction = email.prediction;

      let matchesFilter = true;

      if (this.selectedFilter === 'spam') {

        matchesFilter = prediction === 'spam';

      } else if (this.selectedFilter === 'not_spam') {

        matchesFilter = prediction === 'not_spam';

      } else if (this.selectedFilter === 'review_required') {

        matchesFilter = prediction === 'review_required';
      }

      return matchesSearch && matchesFilter;
    });
  }


  // ==========================================
  // VIEW FULL EMAIL
  // ==========================================

  viewEmail(email: any): void {

    const messageId = email.id || email.message_id;

    if (!messageId) {

      this.detailsError = 'Email ID not found.';

      this.selectedEmail = {
        ...email
      };

      return;
    }

    // Open popup immediately with basic email information.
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

        if (response && response.success && response.email) {

          this.selectedEmail = {
            ...email,
            ...response.email
          };

          console.log(
            'Full email details:',
            this.selectedEmail
          );

        } else {

          this.detailsError =
            response?.error || 'Could not load email details.';
        }

        this.cdr.markForCheck();
      },

      error: (err) => {

        this.detailsLoading = false;

        console.error('Full email API error:', err);

        if (err.status === 401) {

          this.detailsError =
            'Your session has expired. Please login again.';

        } else if (err.status === 404) {

          this.detailsError = 'Email not found.';

        } else {

          this.detailsError =
            err.error?.error ||
            'Unable to load full email details.';
        }

        this.cdr.markForCheck();
      }
    });
  }


  // ==========================================
  // CLOSE FULL EMAIL POPUP
  // ==========================================

  closeEmail(): void {

    this.selectedEmail = null;

    this.detailsLoading = false;
    this.detailsError = '';

    this.cdr.markForCheck();
  }

}
